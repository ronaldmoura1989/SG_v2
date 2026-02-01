-- ============================================================================
-- ESUS Notifica - Análises SQL
-- Consultas úteis para análise epidemiológica dos dados de COVID-19
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. ESTATÍSTICAS GERAIS
-- ----------------------------------------------------------------------------

-- Total de notificações e casos confirmados
SELECT 
    COUNT(*) as total_notificacoes,
    COUNT(CASE WHEN classificacao_final LIKE '%Confirmado%' THEN 1 END) as casos_confirmados,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as testes_positivos,
    COUNT(CASE WHEN resultado_teste = 'Não Reagente' THEN 1 END) as testes_negativos
FROM esus_notifica;

-- ----------------------------------------------------------------------------
-- 2. DISTRIBUIÇÃO GEOGRÁFICA
-- ----------------------------------------------------------------------------

-- Casos por estado (Top 10)
SELECT 
    estado,
    COUNT(*) as total_casos,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos,
    ROUND(100.0 * COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) / 
          NULLIF(COUNT(CASE WHEN resultado_teste IS NOT NULL THEN 1 END), 0), 2) as taxa_positividade
FROM esus_notifica
GROUP BY estado
ORDER BY total_casos DESC
LIMIT 10;

-- Casos por município (Top 20)
SELECT 
    estado,
    municipio,
    COUNT(*) as total_casos,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos
FROM esus_notifica
GROUP BY estado, municipio
ORDER BY total_casos DESC
LIMIT 20;

-- ----------------------------------------------------------------------------
-- 3. EVOLUÇÃO TEMPORAL
-- ----------------------------------------------------------------------------

-- Notificações por mês
SELECT 
    TO_CHAR(data_notificacao, 'YYYY-MM') as mes,
    COUNT(*) as notificacoes,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos
FROM esus_notifica
WHERE data_notificacao IS NOT NULL
GROUP BY TO_CHAR(data_notificacao, 'YYYY-MM')
ORDER BY mes;

-- Notificações por dia (últimos 90 dias)
SELECT 
    DATE(data_notificacao) as data,
    COUNT(*) as notificacoes,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos
FROM esus_notifica
WHERE data_notificacao >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY DATE(data_notificacao)
ORDER BY data;

-- Média móvel de 7 dias
WITH daily_cases AS (
    SELECT 
        DATE(data_notificacao) as data,
        COUNT(*) as casos
    FROM esus_notifica
    WHERE data_notificacao >= '2020-01-01'
    GROUP BY DATE(data_notificacao)
)
SELECT 
    data,
    casos,
    AVG(casos) OVER (
        ORDER BY data 
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) as media_movel_7d
FROM daily_cases
ORDER BY data;

-- ----------------------------------------------------------------------------
-- 4. PERFIL DEMOGRÁFICO
-- ----------------------------------------------------------------------------

-- Distribuição por sexo
SELECT 
    sexo,
    COUNT(*) as total,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) as percentual
FROM esus_notifica
WHERE sexo IS NOT NULL
GROUP BY sexo;

-- Distribuição por faixa etária
SELECT 
    CASE 
        WHEN idade < 10 THEN '0-9'
        WHEN idade < 20 THEN '10-19'
        WHEN idade < 30 THEN '20-29'
        WHEN idade < 40 THEN '30-39'
        WHEN idade < 50 THEN '40-49'
        WHEN idade < 60 THEN '50-59'
        WHEN idade < 70 THEN '60-69'
        WHEN idade < 80 THEN '70-79'
        ELSE '80+'
    END as faixa_etaria,
    COUNT(*) as total,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos,
    ROUND(AVG(idade), 1) as idade_media
FROM esus_notifica
WHERE idade IS NOT NULL
GROUP BY 
    CASE 
        WHEN idade < 10 THEN '0-9'
        WHEN idade < 20 THEN '10-19'
        WHEN idade < 30 THEN '20-29'
        WHEN idade < 40 THEN '30-39'
        WHEN idade < 50 THEN '40-49'
        WHEN idade < 60 THEN '50-59'
        WHEN idade < 70 THEN '60-69'
        WHEN idade < 80 THEN '70-79'
        ELSE '80+'
    END
ORDER BY faixa_etaria;

-- Distribuição por raça/cor
SELECT 
    raca_cor,
    COUNT(*) as total,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) as percentual
FROM esus_notifica
WHERE raca_cor IS NOT NULL
GROUP BY raca_cor
ORDER BY total DESC;

-- ----------------------------------------------------------------------------
-- 5. ANÁLISE CLÍNICA
-- ----------------------------------------------------------------------------

-- Sintomas mais comuns
SELECT 
    sintoma,
    COUNT(*) as frequencia
FROM esus_notifica,
     regexp_split_to_table(sintomas, ',\s*') as sintoma
WHERE sintomas IS NOT NULL
GROUP BY sintoma
ORDER BY frequencia DESC
LIMIT 20;

-- Classificação final dos casos
SELECT 
    classificacao_final,
    COUNT(*) as total,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) as percentual
FROM esus_notifica
WHERE classificacao_final IS NOT NULL
GROUP BY classificacao_final
ORDER BY total DESC;

-- Evolução dos casos
SELECT 
    evolucao_caso,
    COUNT(*) as total,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) as percentual
FROM esus_notifica
WHERE evolucao_caso IS NOT NULL
GROUP BY evolucao_caso
ORDER BY total DESC;

-- ----------------------------------------------------------------------------
-- 6. ANÁLISE DE TESTES
-- ----------------------------------------------------------------------------

-- Tipos de teste realizados
SELECT 
    tipo_teste,
    COUNT(*) as total,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos,
    COUNT(CASE WHEN resultado_teste = 'Não Reagente' THEN 1 END) as negativos,
    ROUND(100.0 * COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) / 
          NULLIF(COUNT(*), 0), 2) as taxa_positividade
FROM esus_notifica
WHERE tipo_teste IS NOT NULL
GROUP BY tipo_teste
ORDER BY total DESC;

-- Fabricantes de teste mais utilizados
SELECT 
    fabricante_teste,
    COUNT(*) as total,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos
FROM esus_notifica
WHERE fabricante_teste IS NOT NULL
GROUP BY fabricante_teste
ORDER BY total DESC
LIMIT 15;

-- Tempo entre início de sintomas e realização do teste
SELECT 
    CASE 
        WHEN dias_ate_teste <= 2 THEN '0-2 dias'
        WHEN dias_ate_teste <= 5 THEN '3-5 dias'
        WHEN dias_ate_teste <= 7 THEN '6-7 dias'
        WHEN dias_ate_teste <= 14 THEN '8-14 dias'
        ELSE '>14 dias'
    END as intervalo,
    COUNT(*) as total
FROM (
    SELECT 
        DATE_PART('day', data_coleta_teste - data_inicio_sintomas) as dias_ate_teste
    FROM esus_notifica
    WHERE data_inicio_sintomas IS NOT NULL 
      AND data_coleta_teste IS NOT NULL
      AND data_coleta_teste >= data_inicio_sintomas
) t
GROUP BY intervalo
ORDER BY intervalo;

-- ----------------------------------------------------------------------------
-- 7. ANÁLISE DE VACINAÇÃO
-- ----------------------------------------------------------------------------

-- Status vacinal dos casos
SELECT 
    CASE 
        WHEN codigo_recebeu_vacina = '1' AND data_segunda_dose IS NOT NULL THEN 'Esquema completo'
        WHEN codigo_recebeu_vacina = '1' AND data_primeira_dose IS NOT NULL THEN 'Parcialmente vacinado'
        WHEN codigo_recebeu_vacina = '2' THEN 'Não vacinado'
        ELSE 'Não informado'
    END as status_vacinal,
    COUNT(*) as total,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos
FROM esus_notifica
GROUP BY 
    CASE 
        WHEN codigo_recebeu_vacina = '1' AND data_segunda_dose IS NOT NULL THEN 'Esquema completo'
        WHEN codigo_recebeu_vacina = '1' AND data_primeira_dose IS NOT NULL THEN 'Parcialmente vacinado'
        WHEN codigo_recebeu_vacina = '2' THEN 'Não vacinado'
        ELSE 'Não informado'
    END
ORDER BY total DESC;

-- Casos com dose de reforço
SELECT 
    COUNT(*) as total_com_reforco,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos_com_reforco
FROM esus_notifica
WHERE data_reforco_dose IS NOT NULL;

-- ----------------------------------------------------------------------------
-- 8. PROFISSIONAIS DE SAÚDE
-- ----------------------------------------------------------------------------

-- Casos entre profissionais de saúde
SELECT 
    profissional_saude,
    COUNT(*) as total,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as positivos,
    ROUND(100.0 * COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) / 
          NULLIF(COUNT(*), 0), 2) as taxa_positividade
FROM esus_notifica
WHERE profissional_saude IS NOT NULL
GROUP BY profissional_saude;

-- ----------------------------------------------------------------------------
-- 9. ANÁLISES AVANÇADAS COM JSONB
-- ----------------------------------------------------------------------------

-- Número de testes por notificação
SELECT 
    num_testes,
    COUNT(*) as quantidade_notificacoes
FROM (
    SELECT jsonb_array_length(testes::jsonb) as num_testes
    FROM esus_notifica
    WHERE testes IS NOT NULL AND testes != '[]'
) t
GROUP BY num_testes
ORDER BY num_testes;

-- Extrair todos os tipos de teste de uma notificação
SELECT 
    id,
    data_notificacao,
    jsonb_array_elements(testes::jsonb)->>'tipoTeste' as tipo_teste,
    jsonb_array_elements(testes::jsonb)->>'resultadoTeste' as resultado
FROM esus_notifica
WHERE testes IS NOT NULL 
  AND testes != '[]'
  AND jsonb_array_length(testes::jsonb) > 1
LIMIT 10;

-- ----------------------------------------------------------------------------
-- 10. PERFORMANCE E QUALIDADE DOS DADOS
-- ----------------------------------------------------------------------------

-- Completude dos dados principais
SELECT 
    COUNT(*) as total_registros,
    COUNT(data_notificacao) as tem_data_notif,
    COUNT(data_inicio_sintomas) as tem_data_sintomas,
    COUNT(sexo) as tem_sexo,
    COUNT(idade) as tem_idade,
    COUNT(municipio_ibge) as tem_municipio,
    COUNT(tipo_teste) as tem_tipo_teste,
    COUNT(resultado_teste) as tem_resultado_teste,
    ROUND(100.0 * COUNT(data_notificacao) / COUNT(*), 2) as perc_completude_notif,
    ROUND(100.0 * COUNT(resultado_teste) / COUNT(*), 2) as perc_completude_teste
FROM esus_notifica;

-- Registros duplicados (se existirem)
SELECT 
    id, 
    COUNT(*) as duplicatas
FROM esus_notifica
GROUP BY id
HAVING COUNT(*) > 1;

-- Índices de performance
SELECT
    schemaname,
    tablename,
    indexname,
    pg_size_pretty(pg_relation_size(indexrelid)) as tamanho
FROM pg_stat_user_indexes
WHERE tablename = 'esus_notifica'
ORDER BY pg_relation_size(indexrelid) DESC;

-- Tamanho da tabela
SELECT 
    pg_size_pretty(pg_total_relation_size('esus_notifica')) as tamanho_total,
    pg_size_pretty(pg_relation_size('esus_notifica')) as tamanho_dados,
    pg_size_pretty(pg_total_relation_size('esus_notifica') - pg_relation_size('esus_notifica')) as tamanho_indices;

-- ============================================================================
-- FIM DAS CONSULTAS
-- ============================================================================
