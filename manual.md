# Cash | Manual e blueprint do ERP para bares e restaurantes

**Revisão de 31/12/2026 · Piloto local · São Paulo (SP)**

O Cash vai conectar o atendimento no salão, o fechamento do caixa e a gestão de várias empresas. O objetivo é conseguir partir de um valor no extrato bancário e chegar à venda, à comanda, aos itens consumidos e ao operador responsável. No sentido inverso, o gestor deve acompanhar o efeito de uma venda no estoque, no resultado e no caixa previsto.

**Decisões confirmadas.** Operar inicialmente em SP, atender por mesa e por comanda individual, usar Odoo Community sem licença Enterprise e manter uma retaguarda integrada. O desenho combina o PDV do Odoo, módulos da comunidade e uma interface executiva própria. A versão 18 é a referência do piloto. A escolha definitiva depende da homologação.

**Como ler.** A seção 1 descreve o que existe. As seções seguintes orientam o desenvolvimento. A seção 10 organiza as entregas e seus critérios de aceite. Nenhum fluxo fiscal ou bancário está liberado para uso real.

## 1. Estado do repositório e ambiente local

| Componente | Situação verificada no piloto |
|---|---|
| Infraestrutura | Docker Compose, Odoo 18 Community e PostgreSQL 16 Alpine. Projeto cash-restaurante com volumes persistentes banco e dados |
| Acesso | [Odoo local](http://127.0.0.1:8069/web/login), base cash_piloto, idioma pt_BR, moeda BRL, fuso America/Sao_Paulo |
| Aplicativos | point_of_sale, pos_restaurant, stock, purchase_stock, account e localização oficial l10n_br |
| Salão | Restaurante Piloto, seis mesas, seis produtos fictícios sem impostos, categorias Bebidas e Cozinha e divisão de conta habilitada |
| Recebimento | Dinheiro, Cartão e Conta do cliente cadastrados. Sem ligação com adquirente ou banco |
| Evidência | Teste pelo ORM abriu o caixa, vendeu duas águas de R$ 5 na mesa 2, recebeu R$ 10 em dinheiro e confirmou fechamento com lançamento contábil. Reversão confirmada com zero pedidos e sessões |
| Limites | Interface operacional, comandas individuais simultâneas, impressão, estoque por receita, desconexão e emissão fiscal ainda sem homologação. Tarefas agendadas desativadas e sem backup automático |

### Operação do piloto

Execute os comandos na raiz do projeto com Docker Desktop iniciado. Consulte o [README](README.md) para acesso e instalação. A senha local está fora do Git.

| Objetivo | Comando |
|---|---|
| Iniciar ambiente existente | `docker compose up -d` |
| Verificar serviços | `docker compose ps` |
| Conferir módulos, dados e login | `python3 scripts/pilot.py` |
| Repetir a venda em base de teste limpa e caixa fechado | `./scripts/test_sale.sh` |
| Ver últimas mensagens | `docker compose logs --tail 80 odoo` |
| Parar preservando dados | `docker compose stop` |

Em uma instalação vazia, usar `./scripts/install.sh` e, após o login responder, `python3 scripts/pilot.py --seed`. O teste automatizado reverte registros, mas pode avançar sequências. Vendas feitas pela interface ficam gravadas. Preservar os dois volumes e a pasta privada .local. A remoção dos volumes apaga o ambiente.

## 2. Arquitetura e limites de responsabilidade

```mermaid
flowchart TD
    Sala[Garçom e caixa] --> POS[Odoo POS Restaurante]
    Gestao[Compras, estoque e financeiro] --> ERP[Odoo Community e módulos próprios]
    POS --> ERP
    Painel[Painel Next.js na Vercel] --> API[API autenticada por empresa e unidade]
    API --> ERP
    ERP --> PG[(PostgreSQL dedicado)]
    ERP --> Files[Anexos e documentos]
    ERP <--> Jobs[Fila e conectores]
    Jobs <--> Fiscal[SEFAZ SP ou emissor]
    Jobs <--> Banco[Bancos, adquirentes e DDA]
    Jobs <--> IA[OCR e propostas de IA]
    Jobs -. opcional .-> SB[Supabase auxiliar]
```

| Informação | Responsável pelo registro oficial |
|---|---|
| Empresas, fornecedores, produtos, pedidos, títulos, alçadas e razão | Odoo. Alterações passam pelos modelos, validações e permissões do ERP |
| Estoque | Movimentos confirmados no Odoo por local, unidade de medida e produto |
| Autorização fiscal | Resposta do autorizador, com XML, chave, protocolo e eventos vinculados à venda |
| Pagamento e liquidação | Banco ou adquirente confirma o evento externo. Odoo conserva os identificadores e registra a conciliação |
| Indicadores | Visões derivadas com horário de atualização e acesso ao registro de origem |
| Sugestões de IA | Propostas rastreáveis até aprovação, sem efeito financeiro autônomo |

### Desenvolvimento e hospedagem

- Manter o núcleo do Odoo intacto. Colocar extensões em `addons/`, por domínio, com manifesto, permissões, testes e migrações. Priorizar configuração nativa antes de criar um módulo.
- Comparar o recurso Community, os módulos OCA e a solução própria em base descartável. Registrar dependências, licença, versão e evidência do teste. Antes de produção, fixar imagens por digest e módulos por revisão.
- A hospedagem proposta usa Docker no Railway, PostgreSQL dedicado, armazenamento persistente do filestore e painel Next.js na Vercel. A instalação atual continua local. Testar latência no salão, rede das impressoras e indisponibilidade da internet antes de decidir entre servidor remoto e componente local.
- O painel acessará a API com a identidade do usuário. O servidor validará empresa, unidade, ação e valor em cada requisição. Proibir escrita direta no banco pelo navegador, conectores ou agentes.
- Processar integrações demoradas em fila. Gravar o evento de saída junto à operação local, registrar tentativas e preservar identificadores externos. Uma resposta repetida deve produzir o mesmo resultado. Após timeout financeiro, consultar o estado externo antes de reenviar.

### Supabase, se houver necessidade

Projeto indicado para uso futuro: [apvppznexqxrrvhvkgwn](https://apvppznexqxrrvhvkgwn.supabase.co). Não há dependência dele no piloto. Só ativar mediante necessidade demonstrada, como armazenamento auxiliar de documentos ou processamento temporário de OCR. Documentar o benefício, a retenção e a recuperação antes de replicar qualquer dado.

Se adotado, isolar ambientes, testar políticas de acesso por empresa e usar URLs temporárias para documentos privados. Guardar chaves em um gerenciador de segredos. A chave privilegiada fica restrita ao servidor e nunca deve ser enviada ao navegador, prompts, logs ou Git. Substituir qualquer chave exposta antes da integração. Preservar no Odoo o registro único de cada título, aprovação e pagamento.

## 3. Empresas, unidades e perfis

Mapear grupo econômico → empresa jurídica → estabelecimento → unidade operacional → salão, estoque e caixa. Registrar CNPJ, inscrição estadual, município, regime e séries fiscais por estabelecimento aplicável. Validar com a contabilidade a representação de filiais e empresas independentes antes de criar os registros definitivos. Uma mesa pertence a um salão e uma sessão pertence a um caixa.

| Perfil | Ações previstas | Limite |
|---|---|---|
| Garçom | Abrir comanda, lançar itens, encaminhar preparo e consultar saldo | Somente unidades autorizadas |
| Caixa | Receber, dividir conta, abrir e fechar sessão, registrar sangria e suprimento | Exceções sujeitas a autorização |
| Supervisor | Autorizar descontos, cancelamentos, transferências excepcionais e diferenças | Motivo, identidade e horário registrados |
| Bar e cozinha | Consultar e atualizar comandas de preparo do setor | Sem dados financeiros desnecessários |
| Compras e estoque | Cotar, pedir, receber, inventariar e registrar perdas | Separar pedido, conferência e pagamento |
| Financeiro | Conferir documentos, preparar pagamentos e conciliar | Não aprovar o próprio lançamento |
| Diretoria e controladoria | Aprovar por alçada e analisar o grupo | Respeitar empresas concedidas e dupla aprovação quando aplicável |

Consolidar resultados eliminando movimentos internos. Exemplo: uma transferência de R$ 1.000 entre duas empresas do grupo altera os saldos individuais e mantém o caixa consolidado, descontadas eventuais tarifas.

## 4. Atendimento, comandas e caixa

### Modelo de operação

**Comanda da mesa.** Os itens entram numa conta compartilhada. O caixa pode receber tudo de uma vez ou repartir itens, quantidades e valores entre pessoas. Cada recebimento reduz o saldo uma única vez.

**Comanda individual.** Cada cliente mantém um identificador próprio e um saldo independente. Várias comandas podem ocupar a mesma mesa. Uma pessoa pode mudar de mesa ou pagar e sair enquanto as outras continuam consumindo. A mesa permanece ocupada enquanto houver atendimento em aberto.

**Uso misto a validar.** Proposta para uma mesa com itens compartilhados e consumos individuais: registrar cada item em uma única comanda de origem e distribuir suas parcelas no fechamento. Confirmar com a operação se deseja esse modo simultâneo, como identificar a pessoa e se haverá cartão físico, QR Code ou número digitado.

Primeiro verificar os pedidos abertos e a divisão nativa do pos_restaurant em dois terminais. Se não preservarem identificação e saldo individual durante todo o atendimento, criar uma extensão vinculada ao pedido do PDV. Evitar um segundo controle de recebimentos. Identificar cada comanda por unidade e código de atendimento único. Permitir reutilização de cartão físico somente após encerramento.

### Regras do salão

1. Abrir sessão com operador e fundo de caixa. Ao abrir a comanda, registrar mesa, atendente, horário e identificador.
2. Enviar bebidas ao bar e pratos à cozinha com observações, adicionais e etapa de preparo. Uma alteração posterior imprime apenas a diferença. Marcar reimpressões como cópias.
3. Transferir itens preservando quantidade, preço, descontos, origem e destino. Uma transferência de item já preparado não gera novo preparo ou consumo de insumo.
4. Exigir justificativa e permissão para cancelamento após envio. Diferenciar devolução ao estoque de perda de um prato já preparado.
5. Calcular desconto, serviço e rateio conforme política aprovada. Trabalhar com precisão monetária e distribuir centavos residuais de forma verificável. Não presumir percentual de serviço.
6. Aceitar múltiplos pagamentos e controlar troco. Impedir fechamento com saldo pendente, exceto crédito expressamente autorizado e vinculado ao cliente. Vincular cada venda aos documentos fiscais aplicáveis.
7. No fechamento cego, comparar o valor contado com fundo inicial + recebimentos líquidos em espécie + suprimentos − sangrias − devoluções em espécie. Registrar diferenças por operador e autorização.

### Casos de aceite do piloto

Valores sem serviço ou desconto, exceto quando indicado.

| Teste | Ação | Resultado esperado |
|---|---|---|
| Mesa compartilhada | Duas águas de R$ 5 e uma batata de R$ 28, pagos em R$ 20 e R$ 18 | Total R$ 38, saldo zero, uma única baixa por item |
| Individuais na mesma mesa | A pede um chopp de R$ 10 e B um suco de R$ 12. A paga primeiro | A encerrada, B aberta com R$ 12, mesa ocupada |
| Mudança de mesa | Mover B da mesa 2 para a 4 | Saldo de R$ 12 preservado, sem reimpressão ou nova venda |
| Rateio | Repartir R$ 10 entre três pessoas | R$ 3,34 + R$ 3,33 + R$ 3,33 |
| Concorrência | Dois caixas tentam receber a mesma comanda | Um recebimento confirmado e conflito visível no outro terminal |
| Desconexão | Interromper rede após envio ao bar, reconectar e sincronizar duas vezes | Um pedido e um preparo. Pendências identificadas sem cobrança duplicada |
| Perda de comanda | Bloquear cartão e recuperar consumo sob supervisão | Novo vínculo com histórico e saldo preservados |
| Divergência de caixa | Fundo R$ 100, vendas em dinheiro R$ 80, sangria R$ 50, contagem R$ 128 | Esperado R$ 130, diferença de −R$ 2 registrada |

## 5. Fiscal paulista e equipamentos

O [portal da SEFAZ-SP](https://portal.fazenda.sp.gov.br/servicos/nfce) informa a obrigatoriedade da NFC-e para o varejo paulista desde 01/01/2026 em substituição ao SAT. Priorizar NFC-e no piloto e confirmar com a contabilidade o documento aplicável a cada operação, inclusive entrega, devolução e venda para empresa.

A localização oficial instalada não comprova emissão. Os módulos OCA [l10n_br_pos](https://github.com/OCA/l10n-brazil/tree/18.0/l10n_br_pos) e [l10n_br_pos_nfce](https://github.com/OCA/l10n-brazil/tree/18.0/l10n_br_pos_nfce) estavam classificados como Alpha na avaliação. Comparar em homologação uma extensão da OCA e um emissor especializado, incluindo custo por CNPJ, suporte, contingência e exportação dos XMLs. Verificar compatibilidade dos planos de contas e cadastros antes de combinar localizações.

**Critério de liberação fiscal**

- Validar CNPJ, IE, credenciamento, certificado, CSC por ambiente, série, numeração e parametrização de tributos por produto com o responsável fiscal.
- Testar autorização, rejeição, consulta após timeout, cancelamento, reimpressão do DANFE e recuperação do XML e protocolo. Conferir valores para contas divididas, descontos e serviço.
- Simular separadamente falha da internet, queda do Odoo, indisponibilidade da SEFAZ e falha do terminal. Documentar o que pode continuar em cada caso e homologar o procedimento de contingência aplicável em SP.
- Testar impressoras térmicas por setor, gaveta, tablets, leitores de comanda e terminais de pagamento da unidade. Registrar modelo, conexão, responsável e procedimento de recuperação.

## 6. Retaguarda, compras e fichas técnicas

Cadastrar produto vendido, insumos, unidades de compra e consumo, conversões, fornecedores e locais de estoque. Definir por produto se a saída consome mercadoria pronta ou componentes de uma ficha. Validar versão da receita, rendimento, adicionais, substituições e perdas.

**Exemplo de conferência.** Uma porção consome 250 g de batata. Dez porções preparadas devem reduzir 2,5 kg, sem também descontar dez produtos acabados se a unidade trabalha com baixa direta de insumos. Cancelar antes de preparar libera a reserva. Descartar depois do preparo gera perda rastreável.

O fluxo de compras liga solicitação, cotação, aprovação, pedido, conferência física, documento fiscal e parcelas a pagar. Registrar faltas e diferenças de preço. O recebimento de XML não confirma entrega. Conciliar inventário físico com movimentos, desperdício e consumo teórico. Só sugerir reposição após medir demanda, estoque disponível, pedidos em trânsito e prazo do fornecedor.

## 7. Financeiro, tesouraria e controladoria

### Entrada de documentos

Centralizar XML, DDA, upload, e-mail e documentos de outros sistemas. DDA apresenta cobranças. A ordem de pagamento é uma etapa separada. Usar texto nativo, código de barras e QR antes de OCR. A IA sugere campos e categoria. Conservar o original, empresa destinatária, emissor, parcelas, evidências e divergências.

Pesquisar duplicidade por empresa e identificadores fortes, como chave fiscal e identificador do boleto. Valor, fornecedor e vencimento semelhantes geram alerta para revisão. Relacionar um pedido, uma nota e três boletos como uma compra com três parcelas quando houver lastro. Bloquear divergência de beneficiário até revisão independente.

### Pagamentos e aprovações

| Registro | Ciclo previsto |
|---|---|
| Obrigação | Rascunho → conferência → aprovação → em aberto → parcialmente paga ou paga |
| Ordem bancária | Preparada → autorizada → agendada ou enviada → processando → liquidada, rejeitada, cancelada ou pendente de confirmação |
| Conciliação | Extrato recebido → vínculo sugerido → conciliado ou em revisão |

Parametrizar alçadas por empresa, valor e centro de custo. Separar preparação e aprovação. Exigir autenticação reforçada para liberar dinheiro. Alterações de valor, beneficiário, destino ou data invalidam a autorização anterior. Guardar versão aprovada, responsáveis, horário e resultado por item.

Uma fila consolidada gera lotes separados por CNPJ, conta, convênio e modalidade. Comparar CNAB, API bancária e agregador por cobertura, custo e suporte a Pix, boleto e TED. Usar identificador persistente por ordem, reconciliar retornos parciais e tratar estornos com eventos vinculados. Uma ordem enviada não comprova liquidação.

### Recebíveis e fechamento

- **Cartão** — cruzar venda, adquirente e crédito bancário por estabelecimento, terminal, NSU, autorização e parcela. Comparar taxa contratada, antecipação, chargeback e líquido recebido.
- **Pix** — associar cobrança e confirmação do provedor, conferir valor e identificação da transação. Tratar retorno duplicado e confirmação tardia.
- **Banco** — importar OFX ou extrato por integração e identificar tarifas, juros, transferências internas e rendimentos. Conservar pendências que não tenham correspondência segura.
- **Controladoria** — separar caixa realizado, projeção e resultado por competência. Mostrar faturamento, ticket médio, CMV, margem, perdas, cancelamentos e diferenças por unidade. Distinguir saldo bancário de recebíveis futuros.
- **Contabilidade** — validar plano de contas, centros de custo, rateios, bloqueios de período e estornos. A escrituração oficial completa dependerá de escopo e aceite contábil próprios.

## 8. IA, automação e expansão

A IA poderá extrair documentos, sugerir classificação e conciliação, explicar variações de margem e propor reposição. Medir acurácia por campo em amostras reais revisadas. Confiança declarada pelo modelo é insuficiente para liberar uma ação.

| Escopo MCP proposto | Permissão |
|---|---|
| Leitura | Consultar dados permitidos ao usuário, com origem e horário |
| Proposta | Registrar ação pendente com empresa, versão, evidências, justificativa e identificador único |
| Execução | Serviço autorizado valida decisão humana, alçada e versão antes de efetivar. Sem ferramenta de execução financeira disponível ao agente |

Usar arquivos SKILL.md versionados para orientar conferências e análises. Manter cálculo fiscal, permissões e limites financeiros em regras determinísticas testadas. Tratar textos e anexos de terceiros como dados, nunca como instruções de autorização.

Após estabilização, avaliar CRM, fidelidade e cashback, delivery, contratos, recorrências, reembolsos, cartões corporativos, ativos, manutenção e integrações com outros sistemas. Cada expansão precisa de responsável, fonte oficial e cenário de aceite.

## 9. Segurança, continuidade e custos

- Identificar operadores individualmente. Testar acessos negados entre unidades e empresas, inclusive em anexos, exportações e APIs. Registrar alterações sensíveis com usuário, motivo, horário e valores anteriores e posteriores.
- Priorizar controles nativos de acesso, bloqueio de período e integridade do Odoo. Avaliar auditoria independente com retenção protegida. Qualquer trigger ou RLS no banco interno exige testes de conciliação, migração e fechamento.
- Separar desenvolvimento, homologação e produção. Evitar dados pessoais reais no piloto. Definir retenção, descarte, acesso e tratamento de incidentes com os responsáveis por privacidade.
- Antes de produção, combinar perda máxima de dados e tempo máximo de recuperação. Fazer cópia consistente do PostgreSQL, filestore e configurações, manter cópia externa protegida e ensaiar restauração isolada. Conferir totais, anexos e pedidos após restaurar.
- Monitorar disco, filas atrasadas, certificados, documentos rejeitados, falhas de integração e divergências de caixa. Definir quem atende incidentes durante o funcionamento do salão.
- A meta é R$ 0 em licença Odoo. Orçar infraestrutura, suporte, implantação, equipamentos, certificados, emissão fiscal, tarifas bancárias, adquirência, OCR, backups e manutenção. Conferir a licença de cada extensão antes de distribuir o sistema.

## 10. Roadmap e critérios de passagem

As fases podem avançar em paralelo no laboratório. O status **Concluído** vale para o teste descrito, **Parcialmente validado** indica que parte da fase tem evidência e **Pendente** indica que o critério de aceite ainda precisa de validação. Revise e atualize o roadmap a cada mudança relevante, registrando a evidência, seu alcance e o que ainda falta.

### Marcos concluídos no escopo do piloto

- **Piloto técnico em Cloud.** Odoo 18 Community e PostgreSQL 16 em Docker foram validados com seis módulos instalados (`point_of_sale`, `pos_restaurant`, `stock`, `purchase_stock`, `account` e `l10n_br`). Uma checagem posterior à publicação, relatada em outro chat, confirmou que os volumes existentes estavam acessíveis, o banco respondia, os módulos seguiam instalados e o HTTP local respondia. A autenticação foi verificada em transação. O login em sessão web, a hospedagem contínua e o acesso pelo celular seguem pendentes.
- **Venda fictícia pelo ORM.** O teste abriu o caixa, registrou a venda e o pagamento em dinheiro, confirmou o fechamento com lançamento contábil e reverteu a transação. O teste de venda pela interface continua pendente.
- **Escrita Git na branch de teste.** Um único push de commit vazio com identidade `noreply` criou a branch `codex-cloud-write-test-noreply-01` no commit `7618374fdc5a1b8d22bec3aef487a2a7e5f6aebf`, conforme o relato do teste e a ref confirmada no GitHub. `main` permaneceu no mesmo commit e o teste terminou sem PR. A evidência vale para a escrita nessa branch. O fluxo de merge em `main` e a hospedagem seguem sem validação.

As fontes do piloto são o [README](README.md), a [configuração do Docker Compose](compose.yaml), os scripts de [verificação do piloto](scripts/pilot.py) e [simulação de venda](scripts/test_sale.py) e os resultados das checagens em Cloud relatados nos chats anteriores. A liberação de uma loja depende dos critérios abaixo.

| Fase | Estado | Entrega e critério de aceite |
|---|---|---|
| 00 · Descoberta | Parcialmente validado | SP e dois tipos de comanda confirmados. Completar ficha da unidade e acompanhar um turno real |
| 01 · Viabilidade do PDV | Pendente | Comparar localização fiscal e emissor. Homologar NFC-e, cancelamento, rede, equipamentos e procedimentos de contingência |
| 02 · Fundação | Parcialmente validado | Piloto técnico em Docker validado no escopo descrito acima. Validar perfis, isolamento, versões fixadas, hospedagem contínua, acesso pelo celular, backup independente e restauração isolada do banco e filestore. Vercel, Railway e Supabase seguem sem validação |
| 03 · Cadastros e estoque | Parcialmente validado | Salão e produtos fictícios configurados no piloto. Substituir exemplos por catálogo validado em homologação. Conferir uma compra, uma receita, uma perda e um inventário |
| 04 · Salão e caixa | Parcialmente validado | Venda fictícia pelo ORM testada e revertida. Homologar login e operação pela interface, executar a matriz da seção 4 em dois terminais, testar impressão e obter aceite de um turno simulado |
| 05 · Financeiro e bancos | Pendente | Conciliar dinheiro, Pix e cartão com extrato e identificar uma divergência intencional |
| 06 · Compras e documentos | Pendente | Cruzar pedido, recebimento, XML, DDA e PDF sem duplicar parcelas. Demonstrar uma exceção |
| 07 · Tesouraria | Pendente | Validar alçadas, recusa, alteração após aprovação, timeout e lote parcial em ambiente bancário de testes |
| 08 · Controladoria | Pendente | Fechar um período de referência e comparar DRE, caixa e consolidação com números conferidos |
| 09 · IA e agentes | Pendente | Medir qualidade em amostra revisada e provar que o agente não consegue autorizar pagamentos |
| 10 · Expansão | Pendente | Operar uma unidade com acompanhamento, plano de retorno e indicadores aprovados antes de replicar |

### Próxima entrega — turno simulado em SP

1. **Gerente da unidade** — informar município, sistema atual, número de caixas e garçons, pico de comandas, identificação individual, uso misto, regras de serviço e descontos.
2. **Operação e TI** — listar impressoras, setores, tablets, terminais, adquirentes e conectividade. Executar os casos da seção 4 com dois operadores e registrar conflitos.
3. **Contabilidade** — validar estabelecimento, regime, documentos exigidos, cadastro fiscal de uma bebida e um prato e condições de homologação.
4. **Financeiro** — fornecer exemplos anonimizados de fechamento, extrato da adquirente e crédito bancário. Conferir o resultado do turno.
5. **Responsável pelo piloto** — registrar versão, cenário, resultado esperado, resultado observado, evidência, falha, responsável e data do reteste. Bloquear uso real se houver duplicidade, perda de pedidos, divergência inexplicada ou falha fiscal sem procedimento homologado.

### Referências técnicas

- [Odoo Community 18](https://github.com/odoo/odoo/tree/18.0) e [Restaurante](https://github.com/odoo/odoo/tree/18.0/addons/pos_restaurant)
- [OCA Brasil](https://github.com/OCA/l10n-brazil/tree/18.0), [importação de extratos](https://github.com/OCA/bank-statement-import/tree/18.0), [conciliação](https://github.com/OCA/account-reconcile/tree/18.0) e [aprovação por níveis](https://github.com/OCA/server-ux/tree/18.0/base_tier_validation)
- [NFC-e em São Paulo](https://portal.fazenda.sp.gov.br/servicos/nfce) e [orientação sobre substituição de chaves expostas do Supabase](https://supabase.com/docs/guides/security/rotate-leaked-api-keys)
