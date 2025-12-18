# 🗑️ Sistema de Gestão de Resíduos SCS (MVP)

Este é um MVP (Produto Viável Mínimo) desenvolvido para otimizar a gestão de resíduos no Setor Comercial Sul (SCS). O sistema conecta a visualização pública de pontos de coleta com dashboards operacionais para o SLU e estratégicos para a Prefeitura.

## 🚀 Funcionalidades Principais

### 1. 🗺️ Mapa Interativo (Público)
- Visualização geolocalizada dos pontos de coleta no SCS.
- **Código de Cores de Status**:
  - 🟢 **Verde (Normal)**: Pontuação < 10 (Situação regular).
  - 🟠 **Laranja (Atenção)**: Pontuação entre 10 e 99.
  - 🔴 **Vermelho (Crítico)**: Pontuação ≥ 100 (Requer ação imediata).
- Fallback automático de mapas (OpenStreetMap) para garantir disponibilidade.

### 2. 🚛 Dashboard SLU (Operacional)
- Focado na equipe de limpeza e despacho.
- **Alertas WhatsApp**:
  - Envio de ordens de serviço diretamente para equipes de campo.
  - Suporte para múltiplos números de telefone (configurável via modal).
  - Envio em massa ou individual.
- Tabela de ocorrências em tempo real com cálculo de prioridade.

### 3. 🏛️ Dashboard Prefeitura (Estratégico)
- Visão gerencial para tomada de decisão.
- Gráficos coloridos e interativos (Chart.js):
  - Distribuição por status (Crítico/Atenção/Normal).
  - Tipos de resíduos mais frequentes.
  - Evolução temporal das ocorrências.

### 4. 🧪 Geração de Dados de Teste
- Botão "Gerar Dados de Teste" para popular o sistema.
- Simula um cenário real com variações de status e tipos de lixo para validar a visualização nos gráficos e mapa.

---

## 🛠️ Tecnologias Utilizadas

- **Backend**: Python com Flask.
- **Banco de Dados**: SQLite (com SQLAlchemy ORM).
- **Frontend**: HTML5, Bootstrap 5, JavaScript.
- **Mapas**: Leaflet.js com tiles do OpenStreetMap.
- **Gráficos**: Chart.js.
- **Ícones**: FontAwesome e Bootstrap Icons.

---

## 📂 Estrutura do Projeto

```text
projetoscs/
├── app.py                  # Núcleo da aplicação: Rotas, Modelos (DB) e Lógica de Negócio.
├── requirements.txt        # Lista de dependências Python.
├── instance/
│   └── scs_ops.db          # Banco de dados SQLite (gerado automaticamente).
└── templates/              # Arquivos HTML (Frontend)
    ├── base.html           # Layout base (cabeçalho, rodapé, scripts comuns).
    ├── home.html           # Página inicial com o Mapa Interativo.
    ├── dashboard_slu.html  # Painel Operacional do SLU.
    └── dashboard_prefeitura.html # Painel Estratégico da Prefeitura.
```

---

## ⚙️ Como Executar

1. **Pré-requisitos**: Certifique-se de ter o Python instalado.

2. **Instalar Dependências**:
   No terminal, execute:
   ```bash
   pip install -r requirements.txt
   ```

3. **Rodar a Aplicação**:
   ```bash
   python app.py
   ```

4. **Acessar**:
   Abra o navegador em `http://localhost:5000`.

---

## 📝 Detalhes de Implementação

- **Cálculo de Prioridade (`app.py`)**:
  A prioridade de um ponto é calculada com base no volume e tipo de ocorrências pendentes. Ocorrências antigas ou de tipos críticos (ex: Orgânico, Entulho) aumentam a pontuação mais rapidamente.
  
- **Integração WhatsApp (`dashboard_slu.html`)**:
  Utiliza a API universal do WhatsApp (`wa.me`) para abrir o chat com a mensagem pré-formatada. Os números são salvos localmente no navegador (`localStorage`) para persistência entre sessões.
