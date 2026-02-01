# ESUS Notifica ETL Pipeline

Pipeline de ETL (Extract, Transform, Load) para extrair dados de notificação de COVID-19 do sistema ESUS Notifica do Ministério da Saúde e carregar em banco de dados PostgreSQL.

## 📋 Requisitos

- Python 3.8+
- PostgreSQL 12+
- Conexão com internet

## 🚀 Instalação

### 1. Clone ou baixe os arquivos

```bash
# Criar diretório do projeto
mkdir esus-notifica-etl
cd esus-notifica-etl
```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar banco de dados

Crie um banco de dados PostgreSQL:

```sql
CREATE DATABASE esus_notifica;
```

### 4. Configurar variáveis de ambiente

Copie o arquivo de exemplo e edite com suas credenciais:

```bash
cp .env.example .env
nano .env
```

Edite o arquivo `.env`:

```env
# PostgreSQL Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=esus_notifica
DB_USER=seu_usuario
DB_PASSWORD=sua_senha

# ETL Configuration
CHUNK_DAYS=30
START_DATE=2019-01-01
END_DATE=2025-12-26
```

## 📊 Estrutura da Tabela

A tabela `esus_notifica` será criada automaticamente com os seguintes campos:

```sql
- id (VARCHAR, PK): ID único da notificação
- data_notificacao (TIMESTAMP): Data da notificação
- data_inicio_sintomas (TIMESTAMP): Data de início dos sintomas
- sexo (VARCHAR): Sexo do paciente
- idade (INTEGER): Idade do paciente
- raca_cor (VARCHAR): Raça/cor
- estado (VARCHAR): Estado do paciente
- municipio (VARCHAR): Município do paciente
- estado_ibge (VARCHAR): Código IBGE do estado
- municipio_ibge (VARCHAR): Código IBGE do município
- sintomas (TEXT): Lista de sintomas
- classificacao_final (VARCHAR): Classificação final do caso
- evolucao_caso (VARCHAR): Evolução do caso
- tipo_teste (VARCHAR): Tipo de teste realizado
- resultado_teste (VARCHAR): Resultado do teste
- data_coleta_teste (TIMESTAMP): Data da coleta do teste
- testes (JSONB): Array completo de testes (formato JSON)
- ... (outros campos)
```

## 🎯 Uso

### Execução Completa

### Modos de Execução

#### 1. Carga Inicial (População Completa)
Para carregar todo o período definido no `.env`:

```bash
# Opção padrão (implícita)
python main.py

# Ou explicitamente:
python main.py --populate
```

#### 2. Atualização Incremental
Para atualizar o banco apenas com dados novos (a partir da última data encontrada no banco até hoje):

```bash
python main.py --update
```
Esta opção é ideal para agendamentos automáticos (cron/scheduler).

### Execução Customizada

Se quiser usar o script diretamente com parâmetros personalizados:

```python
from run_chunked_etl import run_chunked_etl

db_config = {
    'host': 'localhost',
    'database': 'esus_notifica',
    'user': 'seu_usuario',
    'password': 'sua_senha',
    'port': 5432
}

# Executar ETL em chunks de 7 dias
run_chunked_etl(
    db_config=db_config,
    start_date="2022-01-01",
    end_date="2022-12-31",
    chunk_days=7
)
```

## 📈 Monitoramento

Os logs são salvos em:
- Console (output padrão)
- **Geral**: `esus_etl.log` (registra todo o processo)
- **Erros**: `etl_failures.log` (registra apenas os chunks que falharam para fácil reprocessamento)

Exemplo de log:

```
2025-12-26 10:00:00 - INFO - Processing chunk 1/84: 2019-01-01 to 2019-01-30
2025-12-26 10:01:23 - INFO - Page 1: Fetched 10000 records. Total: 10000
2025-12-26 10:02:45 - INFO - ✓ Chunk 1 completed: 25000 records processed
```

## ⚙️ Configurações Importantes

### Tamanho dos Chunks

O parâmetro `CHUNK_DAYS` determina quantos dias de dados são processados por vez:

- **30 dias (recomendado)**: Boa performance, menos requisições
- **7 dias**: Para períodos com muito volume de dados
- **90 dias**: Para períodos com poucos dados

### Tratamento de Erros

O pipeline continua mesmo se um chunk falhar. Chunks com falha são registrados no log e podem ser reprocessados depois.

## 📊 Exemplos de Consultas SQL

### Casos por estado

```sql
SELECT 
    estado,
    COUNT(*) as total_casos,
    COUNT(CASE WHEN resultado_teste = 'Reagente' THEN 1 END) as casos_positivos
FROM esus_notifica
GROUP BY estado
ORDER BY total_casos DESC;
```

### Evolução temporal

```sql
SELECT 
    DATE_TRUNC('month', data_notificacao) as mes,
    COUNT(*) as total_notificacoes
FROM esus_notifica
WHERE data_notificacao >= '2020-01-01'
GROUP BY mes
ORDER BY mes;
```

### Casos por faixa etária

```sql
SELECT 
    CASE 
        WHEN idade < 18 THEN '0-17'
        WHEN idade < 30 THEN '18-29'
        WHEN idade < 50 THEN '30-49'
        WHEN idade < 65 THEN '50-64'
        ELSE '65+'
    END as faixa_etaria,
    COUNT(*) as total
FROM esus_notifica
WHERE idade IS NOT NULL
GROUP BY faixa_etaria
ORDER BY faixa_etaria;
```

### Análise de testes

```sql
SELECT 
    tipo_teste,
    resultado_teste,
    COUNT(*) as quantidade
FROM esus_notifica
WHERE tipo_teste IS NOT NULL
GROUP BY tipo_teste, resultado_teste
ORDER BY tipo_teste, quantidade DESC;
```

### Dados com múltiplos testes (usando JSONB)

```sql
SELECT 
    id,
    data_notificacao,
    jsonb_array_length(testes::jsonb) as num_testes
FROM esus_notifica
WHERE jsonb_array_length(testes::jsonb) > 1
LIMIT 10;
```

## 🔧 Solução de Problemas

### Erro de Timeout

Se ocorrer timeout, reduza o `CHUNK_DAYS` para 7 ou 14 dias.

### Erro de Conexão com PostgreSQL

Verifique:
1. PostgreSQL está rodando: `sudo systemctl status postgresql`
2. Credenciais no `.env` estão corretas
3. Usuário tem permissões adequadas

```sql
-- Dar permissões ao usuário
GRANT ALL PRIVILEGES ON DATABASE esus_notifica TO seu_usuario;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO seu_usuario;
```

### Erro de Memória

Para datasets muito grandes, aumente o batch_size na função `load_data()` ou processe menos dias por vez.

## 📝 Notas Importantes

1. **Rate Limiting**: O script inclui delay de 0.5s entre requisições para evitar sobrecarga no servidor
2. **Upsert**: Dados são inseridos com `ON CONFLICT DO UPDATE`, então re-executar é seguro
3. **Dados Incrementais**: Para atualizações diárias, ajuste `START_DATE` para a data mais recente
4. **Armazenamento**: Cada milhão de registros ocupa aproximadamente 1-2 GB no PostgreSQL

## 📧 Suporte

Para questões sobre a API ESUS Notifica, consulte a documentação oficial do Ministério da Saúde.

## 📄 Licença

Este projeto é fornecido como está, para fins educacionais e de pesquisa.
