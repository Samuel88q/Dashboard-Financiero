import dash
from dash import html, dcc, Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
import pandas as pd
import numpy as np

# --- 1. CARGA DE DATOS ---
# Usamos un límite para que cargue rápido, en producción quitar el limit
url = "https://www.datos.gov.co/resource/ptgf-ywrb.json?$limit=3000"
df = pd.read_json(url)

# Limpieza y preparación
df_cleaned = df.dropna(subset=['totalmontomicro', 'nrodepositos', 'nroretiros'])
cols_num = ['totalmontomicro', 'correspropios', 'correstercerizados', 'nrodepositos', 'nroretiros', 'nropagos']
for col in cols_num:
    if col in df.columns:
        df_cleaned[col] = pd.to_numeric(df_cleaned[col], errors='coerce').fillna(0)

# Definir columna de ubicación
entidad_col = 'entidad' if 'entidad' in df.columns else 'municipio'

# --- 2. CONFIGURACIÓN VISUAL ---
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP]) # Usamos Bootstrap base, el estilo lo da nuestro CSS
server = app.server  # <--- AGREGA ESTA LÍNEA OBLIGATORIAMENTE
app.title = "Finanzas Colombia | Dashboard"

# Configuración de Colores para Gráficas (Paleta Neon/Cyberpunk)
colors = {
    'background': 'rgba(0,0,0,0)', # Transparente para que se vea el CSS
    'text': '#e2e8f0',
    'teal': '#2dd4bf',
    'blue': '#3b82f6',
    'purple': '#8b5cf6',
    'gradient': ['#3b82f6', '#8b5cf6', '#ec4899'] # Azul -> Morado -> Rosa
}

# --- 3. LAYOUT ---
app.layout = dbc.Container([
    
    dbc.Row([
        # --- COLUMNA IZQUIERDA: BARRA LATERAL ---
        dbc.Col([
            html.Div([
                html.H4("Datashhet", className="gradient-text mb-4", style={'fontSize': '2rem'}),
                html.P("Monitor de Inclusión Financiera", className="text-white-50 mb-5"),
                
                html.Label("FILTRAR POR ENTIDAD", className="kpi-title"),
                dcc.Dropdown(
                    id='filtro-entidad',
                    options=[{'label': i.title(), 'value': i} for i in df_cleaned[entidad_col].unique()[:60]],
                    placeholder="Seleccione...",
                    className="mb-4",
                    style={'color': '#333'} # Fix para el texto interno
                ),
                
                html.Div([
                    html.Hr(style={'borderColor': 'rgba(255,255,255,0.1)'}),
                    html.P("Análisis de microcrédito y operaciones bancarias en Colombia.", className="small text-white-50"),
                    html.P("© 2025", className="small text-white-50 mt-5")
                ], style={'marginTop': 'auto'})
                
            ], className="filter-panel d-flex flex-column")
        ], width=12, lg=3, className="p-0 m-0"), # Sin padding para que pegue al borde

        # --- COLUMNA DERECHA: CONTENIDO PRINCIPAL ---
        dbc.Col([
            # HEADER Y KPIs
            dbc.Row([
                dbc.Col(html.H2("Visión General", className="text-white fw-bold mt-4 mb-4"), width=12),
            ]),
            
            dbc.Row([
                dbc.Col(html.Div([
                    html.H6("VOLUMEN MICROCRÉDITO", className="kpi-title"),
                    html.H3(id="kpi-monto", className="kpi-value", style={'color': colors['blue']})
                ], className="glass-card h-100"), width=12, md=4, className="mb-4"),
                
                dbc.Col(html.Div([
                    html.H6("OPERACIONES DEPÓSITOS", className="kpi-title"),
                    html.H3(id="kpi-depositos", className="kpi-value", style={'color': colors['teal']})
                ], className="glass-card h-100"), width=12, md=4, className="mb-4"),
                
                dbc.Col(html.Div([
                    html.H6("RED CORRESPONSALES", className="kpi-title"),
                    html.H3(id="kpi-corresponsales", className="kpi-value", style={'color': colors['purple']})
                ], className="glass-card h-100"), width=12, md=4, className="mb-4"),
            ]),

            # GRÁFICA PRINCIPAL (Histograma con Curva)
            dbc.Row([
                dbc.Col(html.Div([
                    html.Div([
                        html.H5("Distribución de Crédito", className="fw-bold mb-0"),
                        html.Small("Análisis de densidad y dispersión", className="text-white-50")
                    ], className="mb-3"),
                    dcc.Graph(id="grafica-distribucion", style={"height": "350px"}, config={'displayModeBar': False})
                ], className="glass-card mb-4"), width=12)
            ]),

            # FILA INFERIOR (3D y Sunburst)
            dbc.Row([
                dbc.Col(html.Div([
                    html.H5("Análisis Multidimensional (3D)", className="fw-bold mb-3"),
                    dcc.Graph(id="grafica-3d", style={"height": "400px"}, config={'displayModeBar': True})
                ], className="glass-card mb-4"), width=12, lg=7),

                dbc.Col(html.Div([
                    html.H5("Jerarquía Operativa", className="fw-bold mb-3"),
                    dcc.Graph(id="grafica-sunburst", style={"height": "400px"}, config={'displayModeBar': False})
                ], className="glass-card mb-4"), width=12, lg=5),
            ]),

        ], width=12, lg=9, className="px-4") # Padding extra en el contenido
    ], className="g-0") # g-0 quita el gutter (espacio) de bootstrap default
], fluid=True, style={'minHeight': '100vh'})


# --- 4. CALLBACKS ---
@app.callback(
    [Output("kpi-monto", "children"), Output("kpi-depositos", "children"), Output("kpi-corresponsales", "children"),
     Output("grafica-distribucion", "figure"), Output("grafica-3d", "figure"), Output("grafica-sunburst", "figure")],
    [Input("filtro-entidad", "value")]
)
def update_charts(entidad):
    # Filtro
    dff = df_cleaned[df_cleaned[entidad_col] == entidad] if entidad else df_cleaned
    if dff.empty: return "0", "0", "0", {}, {}, {}

    # KPIs
    monto = dff['totalmontomicro'].sum()
    depositos = dff['nrodepositos'].sum()
    corres = dff['correspropios'].sum() + dff['correstercerizados'].sum()
    
    kpi_m = f"${monto/1e9:,.1f} B" if monto > 1e9 else f"${monto/1e6:,.1f} M"
    kpi_d = f"{depositos:,.0f}"
    kpi_c = f"{corres:,.0f}"

    # A) DISTRIBUCIÓN (Mejorada visualmente)
    fig_dist = px.histogram(dff, x="totalmontomicro", nbins=40, 
                            marginal="violin", # Violin es más estético que box
                            color_discrete_sequence=[colors['blue']],
                            opacity=0.8)
    
    fig_dist.update_layout(
        plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
        font_color=colors['text'],
        showlegend=False,
        xaxis=dict(showgrid=False, title="Monto del Crédito"),
        yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.05)', title="Frecuencia"),
        margin=dict(l=20, r=20, t=20, b=20)
    )

    # B) SCATTER 3D (Estilo Cyberpunk)
    dff['Total_Corres'] = dff['correspropios'] + dff['correstercerizados']
    fig_3d = px.scatter_3d(dff, x='Total_Corres', y='nrodepositos', z='nroretiros',
                           color='totalmontomicro', 
                           color_continuous_scale='Bluered_r', # Gradiente moderno
                           size_max=20, opacity=0.9)
    
    fig_3d.update_layout(
        plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
        font_color=colors['text'],
        margin=dict(l=0, r=0, t=0, b=0),
        scene=dict(
            xaxis=dict(backgroundcolor='rgba(0,0,0,0)', gridcolor='rgba(255,255,255,0.1)', title="Corresponsales"),
            yaxis=dict(backgroundcolor='rgba(0,0,0,0)', gridcolor='rgba(255,255,255,0.1)', title="Depósitos"),
            zaxis=dict(backgroundcolor='rgba(0,0,0,0)', gridcolor='rgba(255,255,255,0.1)', title="Retiros")
        )
    )

    # C) SUNBURST (Sin bordes blancos feos)
    sunburst_data = pd.DataFrame([
        {'L1': 'Propios', 'L2': 'Depósitos', 'V': dff['nrodepositos'].sum()},
        {'L1': 'Propios', 'L2': 'Pagos', 'V': dff['nropagos'].sum()},
        {'L1': 'Terceros', 'L2': 'Depósitos', 'V': dff['nrodepositos'].sum()*0.8},
        {'L1': 'Terceros', 'L2': 'Pagos', 'V': dff['nropagos'].sum()*0.8}
    ])
    
    fig_sun = px.sunburst(sunburst_data, path=['L1', 'L2'], values='V',
                          color='V', color_continuous_scale='Deep')
    
    fig_sun.update_traces(marker=dict(line=dict(color='#000000', width=0.5))) # Borde fino oscuro
    fig_sun.update_layout(
        plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
        font_color=colors['text'],
        margin=dict(l=0, r=0, t=0, b=0)
    )

    return kpi_m, kpi_d, kpi_c, fig_dist, fig_3d, fig_sun

if __name__ == '__main__':
    app.run(debug=True, port=8050)