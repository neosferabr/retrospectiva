# Retrospectiva: instruções para o Claude

Este repositório gera uma retrospectiva do ano em 7 stories a partir de exportações
do WhatsApp, do Instagram ou da agenda de contatos. O pipeline roda inteiro na
máquina da pessoa, em Python puro (sem dependências).

Quando alguém pedir para "criar minha retrospectiva", siga a skill
[`criar-retrospectiva`](.claude/skills/criar-retrospectiva/SKILL.md).

## Regras de privacidade (inegociáveis)

1. **Nunca leia o conteúdo bruto das exportações.** Não use `Read`, `cat`, `head`,
   `grep`, `unzip -p`, nem scripts próprios sobre arquivos `.txt`, `.zip`, `.json`,
   `.vcf` ou `.csv` exportados pela pessoa. Quem lê é o pipeline, localmente.
   Você só pode listar nomes de arquivo para achar o certo.
2. **Você só vê agregados.** Comece por `python3 -m retrospectiva diagnostico <arquivo> --json`
   (triagem: tamanho, contexto, temas sensíveis em %), depois rode `python3 -m retrospectiva ... --json` e trabalhe
   com o que ele imprime e com o `.json` gerado em `saida/`, que já passou pelos
   guardrails e pela auditoria.
3. **Nunca afrouxe um guardrail para "fazer funcionar".** Se a auditoria barrar a
   geração (código de saída 3), explique o motivo à pessoa e pare. Não edite os
   léxicos, não remova categorias, não use `--liberar` sem a pessoa pedir.
   Só `religiao` e `alcool` são liberáveis.
   Códigos de saída: 0 ok · 1 dados insuficientes · 2 arquivo não encontrado ·
   3 auditoria barrou · 4 arquivo ou grupo recusado · 5 modo grupo sem combinado.
4. **Consentimento.** Uma conversa de grupo é de várias pessoas. O modo `grupo`
   (com nomes) exige `--combinei-com-o-grupo`. **Nunca passe essa flag sem a pessoa
   confirmar, com as palavras dela, que combinou com o grupo.** Para redes sociais,
   recomende o modo `vitrine` (padrão, sem nomes).
   Não use `--mostrar-contas` (Instagram) sem a pessoa pedir: os @ são de terceiros.
5. **Nada sai da máquina.** Não suba exportações nem resultados para serviços
   externos, gists, issues ou artefatos públicos.
6. **Seja transparente sobre a nuvem.** Antes de rodar o pipeline sobre dados reais
   pela primeira vez, diga em uma frase que o que você ler (saídas agregadas, e
   capturas de tela se tirar) vai para a Anthropic, e que o caminho pelo terminal
   evita isso. Não tire capturas de tela de uma retrospectiva real sem a pessoa
   pedir; para conferir, use os contadores do `--json`.
7. **Grupos sensíveis não geram.** Se o pipeline recusar por tema sensível (código 4),
   explique que é para proteger quem participa e pare. Não sugira contornos (editar
   o arquivo, cortar mensagens, outro mood).
8. **Menores e trabalho.** Pergunte se há menores de idade no grupo quando for postar
   fora dele. Em grupo de trabalho, lembre de conferir informação confidencial e
   recuse usar a retrospectiva para avaliar pessoas.
9. **Ao terminar**, lembre a pessoa de apagar a exportação original (ela tem tudo,
   sem filtro) e ofereça `python3 -m retrospectiva limpar`. Você não apaga a
   exportação: quem apaga é ela.

Detalhes e LGPD: [`PRIVACIDADE.md`](PRIVACIDADE.md).

## Mapa do código

- `retrospectiva/diagnostico.py`: triagem antes de gerar (recusa arquivos gigantes, lê o contexto em agregados).
- `retrospectiva/parsers/`: leem as exportações oficiais (WhatsApp Android e iPhone, Instagram JSON, vCard/CSV).
- `retrospectiva/guardrails/`: léxicos por categoria, normalização, política, auditoria final.
- `retrospectiva/analise/`: transformam dados em 7 stories (contrato por story).
- `retrospectiva/render/template.html`: motor visual dos stories (HTML, CSS e SVG, sem dependências).
- `exemplos/gerar_exemplos.py`: dados 100% fictícios para testes e demos.
- `docs/`: site do GitHub Pages (passo a passo, exemplos, estúdio de templates).
- `muse/`: fluxo **separado** dos salvos do Instagram via Muse (`python3 -m muse resumo.json`). Os temas e a persona são descobertos a partir das hashtags de cada pessoa (sem taxonomia fixa); os cortes ficam em `muse/config.json`. Reaproveita o léxico sensível de `guardrails`. A coleta passa pela nuvem do Muse: avise a pessoa. Trabalhe só com o `--json` e com `saida/muse/stats.json`; o resumo de entrada já vem anônimo (sem @ nem link), mas não o abra sem necessidade. Não misture com o fluxo do WhatsApp.
- `docs/muse/`: guia desse fluxo.

## Comandos

```bash
python3 -m unittest discover -s tests   # testes
make site                               # regera as demos de docs/exemplos
python3 -m retrospectiva whatsapp "<arquivo>" --abrir
```

## Ao contribuir

- Toda nova métrica precisa de: contrato no story, fallback (pular ou substituir) e teste.
- Nenhuma métrica negativa por pessoa ("quem menos fala", "quem some"). Nunca.
- Todo destaque textual respeita o anonimato mínimo (k pessoas distintas). Não afrouxe o `k`.
- Nada de contagem por categoria sensível em arquivo gerado ou em `--json`.
- Novos termos de léxico entram com o motivo no PR. Na dúvida, bloqueie.
- No fluxo `muse/`: nenhum tema, rótulo ou texto pode presumir o perfil de quem salvou. Todo corte novo vai para `muse/config.json` com o motivo, e todo slide novo precisa de condição, fallback e teste em `tests/test_muse.py`.
