// =====================================================================================
// Power Query (M) - Cargar las 4 tablas del modelo
// Inicio > Transformar datos > Nueva consulta > Consulta en blanco > Editor avanzado
// 1) Crear el parámetro  RutaRepo  (Administrar parámetros > Nuevo; tipo Texto), p.ej.  C:\Users\<usuario>\Documents\GitHub\Prueba_analista_de_analitica_prestacion
//    -> así el .pbix no depende de rutas fijas de una sola máquina (y no se rompen al abrirlo en otra).
// 2) Pegar cada bloque en una consulta distinta con el nombre indicado en el comentario.
// IMPORTANTE: usar cultura "en-US" al tipar (los CSV usan punto decimal).
// =====================================================================================

// ---- Consulta: Scoring ----
let
    Origen   = Csv.Document(File.Contents(RutaRepo & "\Data\scoring\scoring_hospitalizacion.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Encab    = Table.PromoteHeaders(Origen, [PromoteAllScalars=true]),
    Tipos    = Table.TransformColumnTypes(Encab, {
                 {"id", Int64.Type}, {"probabilidad", type number}, {"ranking", Int64.Type}, {"percentil", type number},
                 {"nivel_riesgo", type text}, {"prediccion", Int64.Type}, {"periodo", type text}, {"ciudad", type text},
                 {"genero", Int64.Type}, {"grupo_edad", type text}, {"nivel_ingreso", Int64.Type}, {"cantidad_condiciones", Int64.Type},
                 {"ind_cronico", Int64.Type}, {"ind_gestante", Int64.Type}, {"hosp_previa", Int64.Type}, {"urg_previa", Int64.Type},
                 {"grupo_inasistencia", type text}, {"ind_polimedicado", Int64.Type}, {"ind_multi_frecuentador", Int64.Type},
                 {"particion", type text}, {"ind_hospitaliza_real", Int64.Type}}, "en-US")
in Tipos

// ---- Consulta: Curva_Capacidad ----
let
    Origen = Csv.Document(File.Contents(RutaRepo & "\Data\scoring\curva_capacidad.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Encab  = Table.PromoteHeaders(Origen, [PromoteAllScalars=true]),
    Tipos  = Table.TransformColumnTypes(Encab, {{"capacidad_pct", Int64.Type}, {"k_personas", Int64.Type}, {"umbral_probabilidad", type number},
                 {"TP", Int64.Type}, {"FP", Int64.Type}, {"FN", Int64.Type}, {"TN", Int64.Type}, {"precision", type number}, {"recall", type number}, {"lift", type number}}, "en-US")
in Tipos

// ---- Consulta: Metricas_Modelo ----
let
    Origen = Csv.Document(File.Contents(RutaRepo & "\Data\scoring\metricas_modelo.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Encab  = Table.PromoteHeaders(Origen, [PromoteAllScalars=true]),
    Tipos  = Table.TransformColumnTypes(Encab, {{"modelo", type text}, {"metrica", type text}, {"valor", type number}, {"conjunto", type text}}, "en-US")
in Tipos

// ---- Consulta: Segmentos_Riesgo ----
let
    Origen = Csv.Document(File.Contents(RutaRepo & "\Data\scoring\segmentos_riesgo.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Encab  = Table.PromoteHeaders(Origen, [PromoteAllScalars=true]),
    Tipos  = Table.TransformColumnTypes(Encab, {{"variable", type text}, {"valor", type text}, {"personas", Int64.Type}, {"prob_media", type number},
                 {"tasa_real", type number}, {"priorizados", Int64.Type}, {"pct_priorizado", type number}}, "en-US")
in Tipos
