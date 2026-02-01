# ESUS Notifica ETL - Quick Start Guide

## 🚀 Início Rápido (5 minutos)

### Passo 1: Instalar Dependências

```bash
pip install -r requirements.txt
```

### Passo 2: Configurar Banco de Dados

No PostgreSQL, crie o banco:

```sql
CREATE DATABASE data_sus;
```

### Passo 3: Configurar Credenciais

```bash
# Copiar template de configuração
cp .env.example .env

# Editar com suas credenciais
nano .env
```

Exemplo de `.env`:
```
API_USER=user
API_KEY=password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=data_sus
DB_USER=postgres
DB_PASSWORD=sua_senha_aqui
CHUNK_DAYS=30
START_DATE=2019-01-01
END_DATE=2025-12-26
```

### Passo 4: Executar ETL

```bash
```bash
# Carga inicial (todo o período do .env)
python main.py

# OU Atualização Incremental (apenas novos dados)
python main.py --update
```

O script irá:
1. ✅ Criar a tabela automaticamente
2. 📥 Baixar dados da API em chunks
3. 🔄 Transformar e normalizar os dados
4. 💾 Carregar no PostgreSQL

## 📁 Arquivos do Projeto

| Arquivo | Descrição |
|---------|-----------|
| `main.py` | Script principal - execute este! |
| `esus_notifica_etl.py` | Classe principal do ETL |
| `run_chunked_etl.py` | Gerenciador de chunks |
| `config.py` | Carregador de configurações |
| `requirements.txt` | Dependências Python |
| `.env` | Template de configuração |
| `README.md` | Documentação completa |
| `analysis_queries.sql` | Queries SQL para análises |

## ⚙️ Customização Rápida

### Processar apenas um período específico

Edite o `.env`:
```
START_DATE=2024-01-01
END_DATE=2024-12-31
```

### Processar em chunks menores (para períodos com muitos dados)

```
CHUNK_DAYS=7
```

### Processar em chunks maiores (para períodos com poucos dados)

```
CHUNK_DAYS=90
```

## 📊 Após o ETL: Análises Rápidas

### Ver estatísticas gerais
```sql
SELECT COUNT(*) as total FROM esus_notifica;
```

### Casos por estado
```sql
SELECT estado, COUNT(*) as casos 
FROM esus_notifica 
GROUP BY estado 
ORDER BY casos DESC 
LIMIT 10;
```

### Evolução temporal
```sql
SELECT 
    TO_CHAR(data_notificacao, 'YYYY-MM') as mes,
    COUNT(*) as casos
FROM esus_notifica
GROUP BY mes
ORDER BY mes;
```

**📝 Mais consultas disponíveis em `analysis_queries.sql`**

## 🔍 Monitoramento

Os logs ficam em:
- **Console**: output em tempo real
- **Geral**: `esus_etl.log`
- **Falhas**: `etl_failures.log`

Exemplo de progresso:
```
2025-12-26 10:00:00 - INFO - Processing chunk 1/84: 2019-01-01 to 2019-01-30
2025-12-26 10:01:23 - INFO - ✓ Chunk 1 completed: 25000 records processed
```

## ⚠️ Troubleshooting Rápido

### Erro: "connection refused"
- PostgreSQL está rodando? `sudo systemctl status postgresql`
- Credenciais corretas no `.env`?

### Erro: "timeout"
- Reduza `CHUNK_DAYS` para 7 dias
- Verifique sua conexão de internet

### Erro: "permission denied"
```sql
GRANT ALL PRIVILEGES ON DATABASE esus_notifica TO seu_usuario;
```

## 📞 Próximos Passos

1. ✅ Execute o ETL básico
2. 📊 Explore os dados com `analysis_queries.sql`
3. 🔧 Customize para suas necessidades
4. 🚀 Automatize com cron/scheduler

## 💡 Dicas

- **Primeira vez**: Comece com um período pequeno (ex: 1 mês) para testar
- **Performance**: Use índices! (já incluídos automaticamente)
- **Atualizações**: Re-execute com `START_DATE` da última data para dados incrementais
- **Backup**: `pg_dump esus_notifica > backup.sql`

Boa análise! 🎉
