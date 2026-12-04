# Privacidade, ética e LGPD

Grupo de WhatsApp é conversa privada de várias pessoas. Este documento explica,
sem letra miúda, como a Retrospectiva trata esses dados, o que a LGPD
(Lei 13.709/2018) diz sobre isso e quais controles o código impõe.

> Este texto é a leitura do projeto sobre a lei, não um parecer jurídico. Se você
> pretende usar a Retrospectiva em contexto profissional ou comercial, consulte
> um advogado ou o encarregado de dados (DPO) da sua organização.

## Quem trata os dados

| Quem | Papel |
|---|---|
| **Você**, que exportou a conversa e roda o programa | Quem decide gerar, o que postar e para quem. |
| **A Neosfera** | Escreveu o código. **Não recebe, não vê e não guarda** dado nenhum: não existe servidor. |
| **A Anthropic**, só se você usar o Claude | Recebe os comandos e as saídas agregadas que o Claude lê (veja abaixo). |

**Uso pessoal.** A LGPD não se aplica ao tratamento feito "por pessoa natural para
fins exclusivamente particulares e não econômicos" (art. 4º, I). Fazer a
retrospectiva do seu grupo, para você e para o grupo, se encaixa aqui.

**Quando deixa de ser pessoal.** Se uma empresa usa a Retrospectiva sobre grupos
de clientes, alunos ou funcionários, ou se o resultado vira peça de marketing,
o uso passa a ser econômico. Aí a exceção não vale: é preciso uma base legal
(art. 7º) e, para dados sensíveis, consentimento específico (art. 11).
**Não recomendamos esse uso.**

## Dados sensíveis

A LGPD chama de sensível o dado sobre convicção religiosa, opinião política,
filiação a sindicato ou organização religiosa, filosófica ou política, saúde,
vida sexual, origem racial ou étnica, e dados genéticos ou biométricos (art. 5º, II).
Numa conversa de grupo, esses temas aparecem o tempo todo. O que fazemos:

| Tema sensível | Controle |
|---|---|
| Política e filiação sindical ou partidária | Bloqueado sempre, não liberável. |
| Sexo | Bloqueado sempre, não liberável. |
| Saúde e luto | Nunca vira destaque. A semana de um luto é pulada no story "o momento". |
| Religião | Bloqueada por padrão. Liberável só a pedido (`--liberar religiao`), porque "amém" é parte da identidade de muita família. |
| Origem racial ou étnica | Ofensas raciais estão no léxico de ofensas. Termos neutros não são filtrados (ex.: "branco" pegaria "vinho branco"). É uma limitação conhecida. |

Além de filtrar mensagens, evitamos **inferências** sobre o grupo:

- **Sem contagem por tema sensível.** O arquivo gerado não diz "8 mensagens de
  política" nem "30 de saúde": só o total de mensagens filtradas.
- **Grupo sobre tema sensível não gera.** Se mais de 15% das mensagens de texto
  são sobre política, saúde, sexo ou drogas, o grupo existe por causa de um dado
  sensível (um grupo de pacientes, de militância, de recuperação). Uma
  retrospectiva dele revelaria algo sobre quem participa, mesmo sem nomes. O
  programa se recusa a gerar (código de saída 4), e isso não é liberável.
- **Grupo religioso** (mais de 15% de religião) gera um aviso: postar revela a
  fé de quem participa.

## Os princípios da LGPD, no código

| Princípio (art. 6º) | Como aparece |
|---|---|
| **Finalidade e adequação** | O programa só faz uma coisa: os 7 stories. Não existe exportação de dados, ranking de pessoas nem relatório por membro. |
| **Necessidade** (mínimo necessário) | Mídias (fotos, áudios, vídeos) nunca são abertas. Notas de contatos, e-mails e endereços são ignorados. O resultado guarda só agregados. |
| **Transparência** | Léxicos abertos em texto. Cada retrospectiva traz um painel do que foi filtrado. Este documento. |
| **Segurança** | Tudo roda localmente, sem rede. A auditoria final barra a gravação se algo sensível escapar (código 3). Zips suspeitos e arquivos gigantes são recusados antes de ler (código 4). |
| **Prevenção** | Na dúvida, bloqueia. Privacidade por padrão: modo vitrine e @ do Instagram ocultos. |
| **Não discriminação** | Nenhuma métrica negativa por pessoa ("quem menos fala", "quem some"), nem no código. Trabalho nunca mostra métrica individual. |

## As pessoas do grupo (titulares)

Quem está no grupo não pediu para estar na sua retrospectiva. Por isso:

1. **Anonimato mínimo.** Uma palavra, frase ou emoji só vira destaque se foi
   usado por **pelo menos 3 pessoas diferentes** (2 numa dupla). O "bordão do
   ano" nunca é o cacoete de uma pessoa só, nem um assunto que só ela trouxe.
2. **Nomes protegidos.** Nomes dos participantes, e nomes próprios citados nas
   conversas, nunca entram nos tops. No modo vitrine (padrão), nenhum nome aparece.
3. **Consentimento para nomes.** O modo grupo mostra primeiros nomes, só em fatos
   positivos. Ele só roda com `--combinei-com-o-grupo`: você declara que combinou
   com o grupo antes. O resultado é para mandar no próprio grupo, nunca em rede social.
4. **Comunidade** (condomínio, bairro, grupos grandes) é sempre vitrine.
5. **Menores de idade.** O programa não tem como saber se há crianças ou
   adolescentes no grupo (art. 14). Se houver, não poste fora do grupo.
6. **Direitos de quem participa.** Qualquer pessoa do grupo pode pedir que você
   não poste, ou que apague o que gerou. Respeite. `python3 -m retrospectiva limpar`
   apaga os resultados.

## Se você usar o Claude

O Claude Code roda os comandos no seu computador, mas **o modelo de IA roda na
nuvem da Anthropic**, nos EUA. Tudo o que o Claude lê vai para lá: os comandos, as
saídas que ele lê e as capturas de tela, se ele tirar alguma.

- As instruções do projeto ([`CLAUDE.md`](CLAUDE.md)) proíbem o Claude de abrir a
  exportação. Ele só lê a saída já filtrada: números, horários e palavras que
  passaram nos guardrails e no anonimato mínimo.
- Mesmo agregada, essa saída fala do seu grupo (ex.: "interessante" foi a palavra
  do ano, 16 pessoas, pico às quartas). Ela é enviada à Anthropic, o que pela LGPD
  é uma transferência internacional (art. 33).
- O `--json` que o Claude lê não traz contagem por tema sensível.
- **Quer zero IA no caminho?** Use o terminal. O resultado é o mesmo.

## Depois de gerar

- A exportação original (o `.zip` ou `.txt`) continua no seu computador **com
  tudo, sem filtro**, inclusive fotos e áudios de outras pessoas. Quando terminar,
  apague-a.
- O HTML gerado é um arquivo único. Ele contém só o que aparece nos stories e
  no painel de guardrails. Mesmo assim, prefira postar prints ou vídeos dos
  stories a mandar o arquivo.
- `python3 -m retrospectiva limpar` apaga as retrospectivas geradas em `saida/`.

## Usos que não apoiamos

A licença MIT não proíbe usos, mas este projeto foi feito para celebrar, não para vigiar. Não use a Retrospectiva para:

- monitorar ou avaliar funcionários, alunos ou membros de um grupo;
- analisar grupos de clientes para fins comerciais;
- expor, ridicularizar ou investigar alguém;
- processar conversas de que você não participa.

Achou um caso em que algo sensível chegou à tela? É uma falha de segurança. Veja o [SECURITY.md](SECURITY.md).
