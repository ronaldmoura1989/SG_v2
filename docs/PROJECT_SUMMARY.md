# 📦 ESUS Notifica ETL Pipeline - Resumo do Projeto

## 🎯 O que foi criado

Um pipeline completo de ETL (Extract, Transform, Load) para extrair dados de notificações de COVID-19 do sistema ESUS Notifica do Ministério da Saúde do Brasil e carregar em PostgreSQL.

## 📂 Arquivos Entregues

### Scripts Python (Executáveis)

1. **main.py** ⭐
   - Script principal para executar
   - Usa configurações do arquivo .env
   - Mais simples de usar

2. **esus_notifica_etl.py**
   - Classe principal do ETL
   - Contém toda lógica de Extract, Transform, Load
   - Pode ser importada e customizada

3. **run_chunked_etl.py**
   - Gerencia processamento em chunks (pedaços)
   - Divide período grande em partes menores
   - Continua mesmo se um chunk falhar

4. **config.py**
   - Carrega configurações do .env
   - Centraliza todas as settings

### Arquivos de Configuração

5. **requirements.txt**
   - Lista de dependências Python
   - Instalar com: `pip install -r requirements.txt`

6. **.env.example**
   - Template de configuração
   - Copiar para .env e preencher suas credenciais

### Documentação

7. **README.md**
   - Documentação completa e detalhada
   - Inclui exemplos de uso
   - Troubleshooting

8. **QUICKSTART.md**
   - Guia de início rápido (5 minutos)
   - Passo a passo simplificado

### Análises SQL

9. **analysis_queries.sql**
   - +50 queries SQL prontas para usar
   - Análises epidemiológicas
   - Estatísticas demográficas, geográficas, temporais

## 🔄 Como Funciona

### 1. Extração (Extract)
```python
# Faz requisições à API do ESUS Notifica
# URL: https://notifica-prd-es.saude.gov.br/desc-esus-notifica-estado-*/_search
# Usa Elasticsearch scroll API para paginação
# Processa em chunks de 30 dias (configurável)
```

### 2. Transformação (Transform)
```python
# Normaliza campos de data
# Extrai dados dos arrays JSON (testes)
# Organiza em estrutura tabular
# Trata valores nulos
```

### 3. Carga (Load)
```python
# Cria tabela PostgreSQL automaticamente
# Usa UPSERT (INSERT ... ON CONFLICT UPDATE)
# Processa em batches de 1000 registros
# Cria índices automaticamente
```

## 📊 Estrutura da Tabela PostgreSQL

```sql
esus_notifica (
    id VARCHAR(50) PRIMARY KEY,
    data_notificacao TIMESTAMP,
    sexo VARCHAR(20),
    idade INTEGER,
    estado VARCHAR(100),
    municipio VARCHAR(100),
    sintomas TEXT,
    classificacao_final VARCHAR(200),
    tipo_teste VARCHAR(200),
    resultado_teste VARCHAR(50),
    testes JSONB,  -- Array completo de testes
    ... (30+ campos)
)
```

**Índices criados automaticamente:**
- data_notificacao
- estado_ibge
- municipio_ibge
- classificacao_final
- resultado_teste

## ⚡ Características Principais

### ✅ Robusto
- Tratamento de erros
- Continua mesmo se um chunk falhar
- Logs detalhados

### ✅ Eficiente
- Processamento em chunks
- Batch insert (1000 registros por vez)
- Índices automáticos

### ✅ Seguro
- UPSERT evita duplicação
- Configurações em arquivo .env (não no código)
- Validação de dados

### ✅ Flexível
- Chunk size configurável
- Período configurável
- Fácil de customizar

## 🚀 Como Usar

### Instalação Rápida
```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Configurar .env
cp .env.example .env
nano .env  # Editar com suas credenciais

# 3. Executar
python main.py
```

### Configuração do .env
```env
API_USER=user
API_KEY=password

DB_HOST=localhost
DB_PORT=5432
DB_NAME=esus_notifica
DB_USER=seu_usuario
DB_PASSWORD=sua_senha

CHUNK_DAYS=30
START_DATE=2019-01-01
END_DATE=2025-12-26
```

## 📈 Exemplo de Uso

### Caso 1: Processar todos os dados desde 2019
```bash
# Editar .env
START_DATE=2019-01-01
END_DATE=2025-12-26
CHUNK_DAYS=30

# Executar
python main.py
```

### Caso 2: Atualização diária
```bash
# Editar .env
START_DATE=2025-12-25  # Ontem
END_DATE=2025-12-26    # Hoje
CHUNK_DAYS=1

# Executar
python main.py
```

### Caso 3: Processar apenas 2024
```bash
# Editar .env
START_DATE=2024-01-01
END_DATE=2024-12-31
CHUNK_DAYS=30

# Executar
python main.py
```

## 🔍 Monitoramento

### Logs em Tempo Real
```
2025-12-26 10:00:00 - INFO - Processing chunk 1/84: 2019-01-01 to 2019-01-30
2025-12-26 10:01:23 - INFO - Page 1: Fetched 10000 records
2025-12-26 10:02:45 - INFO - ✓ Chunk 1 completed: 25000 records processed
```

### Arquivo de Log
- Tudo salvo em `esus_etl.log`
- Útil para debug e auditoria

## 📊 Análises Disponíveis

O arquivo `analysis_queries.sql` inclui queries para:

1. **Estatísticas gerais**
   - Total de notificações
   - Taxa de positividade
   
2. **Distribuição geográfica**
   - Casos por estado
   - Casos por município
   
3. **Evolução temporal**
   - Casos por mês/dia
   - Médias móveis
   
4. **Perfil demográfico**
   - Por sexo, idade, raça/cor
   
5. **Análise clínica**
   - Sintomas mais comuns
   - Classificação final
   - Evolução dos casos
   
6. **Testes**
   - Tipos de teste
   - Taxa de positividade
   - Fabricantes

## 💡 Vantagens sobre SQLite

Você perguntou sobre SQLite vs PostgreSQL. Para este projeto, PostgreSQL é MUITO melhor porque:

✅ **Performance com grandes volumes**
- SQLite trava com milhões de registros
- PostgreSQL gerencia facilmente

✅ **JSONB nativo**
- Campo `testes` é JSONB
- Queries eficientes em arrays JSON

✅ **Índices avançados**
- GIN index para JSONB
- Índices parciais

✅ **Concurrent writes**
- SQLite trava ao escrever
- PostgreSQL permite múltiplas conexões

✅ **Análises complexas**
- Window functions
- CTEs (Common Table Expressions)
- Aggregate functions avançados

## 🎓 Próximos Passos Sugeridos

1. ✅ Executar ETL para um período pequeno (teste)
2. 📊 Explorar dados com as queries SQL
3. 🔧 Criar suas próprias análises
4. 📈 Integrar com ferramentas de BI (Power BI, Metabase, etc.)
5. 🤖 Automatizar execução diária (cron, scheduler)

## 🆘 Precisa de Ajuda?

1. **README.md** - Documentação completa
2. **QUICKSTART.md** - Início rápido
3. **analysis_queries.sql** - Exemplos de análises

## 📝 Notas Técnicas

- **API Rate Limiting**: 0.5s delay entre requests
- **Scroll Timeout**: 5 minutos
- **Batch Size**: 10.000 registros (máx. Elasticsearch)
- **Insert Batch**: 1.000 registros por operação

## ✨ Resumo

Você tem agora um **pipeline completo e profissional** para:
1. ✅ Extrair dados do ESUS Notifica
2. ✅ Transformar e normalizar
3. ✅ Carregar em PostgreSQL
4. ✅ Analisar com SQL

Tudo configurável, robusto, documentado e pronto para produção! 🚀

---

**Criado em**: 26 de Dezembro de 2025
**Para**: Análise epidemiológica de dados COVID-19 do Brasil
**Período**: 01/01/2019 - 26/12/2025
