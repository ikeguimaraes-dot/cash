# Cash — piloto local de bar e restaurante

Odoo 18 Community e PostgreSQL 16 em Docker Compose. Base cash_piloto, empresa fictícia, BRL, pt_BR, America/Sao_Paulo. Ambiente restrito ao Mac, com tarefas cron desativadas. A imagem 18.0 testada reportou 18.0-20261223. A tag pode receber atualizações.

## Acesso

Abra http://127.0.0.1:8069/web/login com usuário admin. Para copiar a senha no Mac, execute na raiz do projeto:

    pbcopy < .local/admin

Abra Ponto de Venda e inicie a sessão de Bar e Restaurante • Piloto. Para testar manualmente, abra com zero, selecione a mesa 2, lance duas águas minerais e receba R$ 10 em dinheiro. Confira o fechamento. Uma venda manual ficará registrada.

## Operação local

- Iniciar novamente com `docker compose up -d`.
- Parar com `docker compose stop`.
- Consultar logs com `docker compose logs --tail 80 odoo`.
- Verificar login, módulos e dados com `python3 scripts/pilot.py`.
- Simular venda via ORM com o caixa fechado em base limpa usando `./scripts/test_sale.sh`. A transação é revertida e sequências podem avançar.

Preserve os volumes banco e dados e a pasta privada .local. Não execute docker compose down -v. Não compartilhe as credenciais. Não há backup automático configurado.

## Nova instalação em ambiente vazio

Com Docker Compose e Python 3 disponíveis, execute `./scripts/install.sh`. Quando a página de login estiver disponível, execute `python3 scripts/pilot.py --seed` para criar o salão e seis produtos fictícios sem impostos. A instalação recusa uma base preexistente.

## Critérios para avançar

1. Levantar UF, regime, CNPJ, adquirentes, equipamentos, comandas, serviço e setores de impressão da unidade piloto.
2. Validar na interface divisão, transferência de mesa, cancelamento, fechamento com diferença, impressão no bar e cozinha, desconexão e sincronização.
3. Homologar NFC-e, contingência e cancelamento. A localização instalada é l10n_br oficial. Os módulos OCA l10n_br_pos e l10n_br_pos_nfce 18.0 são Alpha. Avaliar em base separada antes de escolher a localização definitiva.
4. Homologar TEF, Pix, recebíveis e conciliação. Configurar fichas técnicas, consumo de insumos, permissões e restauração de backups antes de produção.

O cadastro de Cartão é apenas uma forma de pagamento local. Nenhum provedor, certificado ou equipamento está conectado.
