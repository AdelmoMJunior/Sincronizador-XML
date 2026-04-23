# Sincronizador XML

Aplicativo que faz o envio de XMLs automáticamente para a contabilidade no primeiro dia do mês (ou próxima execução do aplicativo)

# XML PARSER

Com base nos diretórios informados no GUI de configuração, o aplicativo varre as subpastas com estrutura específica e coleta todos os XMLs para envio e análise.

# SUMMARY

Após coletar todos os XMLs, o aplicativo faz a soma de todas notas autorizadas e canceladas, separando as Autorizadas por totais de CFOP para conferência da contabilidade, é informado também o total de Canceladas e quantidade de notas inutilizadas.

# FUTURO

Será adicionado configuração para sistema de origem dos arquivos, tendo em vista que cada um tem seu próprio esquema de pastas/subpastas para armazenamento e separação dos XMLs.

Possibilidade de Criação de API para upload dos XMLs para B2/S3/R2 e consultar os XMLs e Summary por interface Web.
