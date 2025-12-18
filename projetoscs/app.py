from flask import Flask, render_template, request, redirect, url_for, jsonify, send_file, Response
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import csv
import io
import random

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///scs_ops.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- Models ---

class Point(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200))
    # Operational metrics (could be dynamic, but stored for simple sorting)
    priority_score = db.Column(db.Float, default=0.0)
    
    occurrences = db.relationship('Occurrence', backref='point', lazy=True)

class Occurrence(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    point_id = db.Column(db.Integer, db.ForeignKey('point.id'), nullable=False)
    waste_type = db.Column(db.String(50), nullable=False) # e.g., 'Lixo Comum', 'Entulho', 'Verde'
    timestamp = db.Column(db.DateTime, default=datetime.now)
    status = db.Column(db.String(20), default='Pendente') # Pendente, Em Andamento, Resolvido
    notes = db.Column(db.String(200))

# --- Helpers ---

def calculate_priority(point):
    """
    Simple algorithm to calculate priority score based on:
    - Number of pending occurrences
    - Recency of occurrences
    """
    pending_count = Occurrence.query.filter_by(point_id=point.id, status='Pendente').count()
    
    # Simple score: 10 points per pending issue
    # We could add time-based weights later
    score = pending_count * 10
    
    # Update point score
    point.priority_score = score
    db.session.commit()
    return score

def seed_demo_data():
    db.create_all()
    if Point.query.count() == 0:
        points = [
            Point(name="SCS Quadra 1 Bloco A", latitude=-15.795, longitude=-47.890),
            Point(name="SCS Quadra 2 Bloco C", latitude=-15.796, longitude=-47.892),
            Point(name="SCS Quadra 3 - Ponto de Ônibus", latitude=-15.797, longitude=-47.889),
            Point(name="SCS Quadra 4 - Beco", latitude=-15.798, longitude=-47.891),
            Point(name="SCS Quadra 5 - Entrada", latitude=-15.799, longitude=-47.893),
        ]
        db.session.add_all(points)
        db.session.commit()
    # Reset occurrences for a clean demo
    Occurrence.query.delete()
    db.session.commit()
    pts = Point.query.all()
    waste_types = ['Lixo Comum', 'Orgânico', 'Entulho', 'Verde', 'Volumoso']
    # Controlled distribution to guarantee Normal/Atenção/Crítico variety
    ranges = [(0, 1), (1, 3), (3, 5), (6, 9), (10, 14)]
    for idx, p in enumerate(pts):
        low, high = ranges[min(idx, len(ranges) - 1)]
        n_pending = random.randint(low, high)
        n_inprog = random.randint(2, 5)
        n_resolved = random.randint(5, 12)
        total = n_pending + n_inprog + n_resolved
        for i in range(total):
            wt = random.choice(waste_types)
            ts = datetime.now() - timedelta(hours=random.randint(0, 48), minutes=random.randint(0, 59))
            if i < n_pending:
                st = 'Pendente'
            elif i < n_pending + n_inprog:
                st = 'Em Andamento'
            else:
                st = 'Resolvido'
            db.session.add(Occurrence(point_id=p.id, waste_type=wt, timestamp=ts, status=st))
        db.session.commit()
        calculate_priority(p)

# --- Routes ---

@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        point_id = request.form.get('point_id')
        waste_type = request.form.get('waste_type')
        notes = request.form.get('notes')
        
        new_occ = Occurrence(point_id=point_id, waste_type=waste_type, notes=notes)
        db.session.add(new_occ)
        db.session.commit()
        
        # Update score
        point = Point.query.get(point_id)
        calculate_priority(point)
        
        return redirect(url_for('home'))

    points = Point.query.all()
    # Serialize for JS
    points_data = []
    for p in points:
        calculate_priority(p) # Refresh score
        points_data.append({
            'id': p.id,
            'name': p.name,
            'lat': p.latitude,
            'lng': p.longitude,
            'score': p.priority_score,
            'status': 'Crítico' if p.priority_score >= 100 else 'Atenção' if p.priority_score >= 10 else 'Normal'
        })
    return render_template('home.html', points=points, points_data=points_data)

@app.route('/dashboard/slu')
def dashboard_slu():
    # Priority Queue: Points with highest score first
    priority_points = Point.query.order_by(Point.priority_score.desc()).limit(15).all()
    
    # SLU Needs Operational Stats
    # 1. Occurrences by Waste Type (What equipment do we need?)
    waste_counts = db.session.query(Occurrence.waste_type, db.func.count(Occurrence.id)).filter_by(status='Pendente').group_by(Occurrence.waste_type).all()
    waste_labels = [w[0] for w in waste_counts]
    waste_data = [w[1] for w in waste_counts]
    
    # 2. Total Pending vs Resolved Today (Efficiency)
    # For simplicity, just total pending vs total resolved
    total_pending = Occurrence.query.filter_by(status='Pendente').count()
    total_resolved = Occurrence.query.filter_by(status='Resolvido').count()

    return render_template('dashboard_slu.html', 
                         priority_points=priority_points,
                         waste_labels=waste_labels,
                         waste_data=waste_data,
                         total_pending=total_pending,
                         total_resolved=total_resolved)

@app.route('/dashboard/prefeitura')
def dashboard_prefeitura():
    # Stats
    total_pending = Occurrence.query.filter_by(status='Pendente').count()
    total_resolved = Occurrence.query.filter_by(status='Resolvido').count()
    
    # Priority Summary for Admin
    critical_points = Point.query.filter(Point.priority_score > 20).count()
    
    # Data for Charts
    # 1. Waste Type Distribution (Pie Chart)
    waste_counts = db.session.query(Occurrence.waste_type, db.func.count(Occurrence.id)).group_by(Occurrence.waste_type).all()
    waste_labels = [w[0] for w in waste_counts]
    waste_data = [w[1] for w in waste_counts]
    
    # 2. Status Distribution (Bar Chart - simplified)
    status_counts = db.session.query(Occurrence.status, db.func.count(Occurrence.id)).group_by(Occurrence.status).all()
    status_labels = [s[0] for s in status_counts]
    status_data = [s[1] for s in status_counts]

    return render_template('dashboard_prefeitura.html', 
                         total_pending=total_pending,
                         total_resolved=total_resolved,
                         critical_points=critical_points,
                         waste_labels=waste_labels,
                         waste_data=waste_data,
                         status_labels=status_labels,
                         status_data=status_data)

@app.route('/resolve/<int:occ_id>')
def resolve_occurrence(occ_id):
    occ = Occurrence.query.get_or_404(occ_id)
    occ.status = 'Resolvido'
    db.session.commit()
    calculate_priority(occ.point)
    # Redirect back to SLU dashboard as they are the ones resolving
    return redirect(url_for('dashboard_slu'))

@app.route('/export_csv')
def export_csv():
    occurrences = Occurrence.query.all()
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow(['ID', 'Local', 'Tipo', 'Data', 'Status'])
    
    # Data
    for o in occurrences:
        writer.writerow([
            o.id,
            o.point.name,
            o.waste_type,
            o.timestamp.strftime('%Y-%m-%d %H:%M'),
            o.status
        ])
    
    return Response(
        output.getvalue().encode('utf-8-sig'),
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=relatorio_scs.csv"}
    )

# --- Init DB ---
@app.cli.command("init-db")
def init_db():
    db.create_all()
    
    # Seed if empty
    if Point.query.count() == 0:
        # SCS locations (approximate coordinates for demo)
        points = [
            Point(name="SCS Quadra 1 Bloco A", latitude=-15.795, longitude=-47.890),
            Point(name="SCS Quadra 2 Bloco C", latitude=-15.796, longitude=-47.892),
            Point(name="SCS Quadra 3 - Ponto de Ônibus", latitude=-15.797, longitude=-47.889),
            Point(name="SCS Quadra 4 - Beco", latitude=-15.798, longitude=-47.891),
            Point(name="SCS Quadra 5 - Entrada", latitude=-15.799, longitude=-47.893),
        ]
        db.session.add_all(points)
        db.session.commit()
        print("Database initialized with seed data.")
    else:
        print("Database already exists.")

@app.cli.command("seed-demo")
def seed_demo():
    seed_demo_data()
    print("Demo data seeded.")

@app.route('/seed_demo')
def seed_demo_route():
    seed_demo_data()
    return redirect(url_for('dashboard_slu'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
