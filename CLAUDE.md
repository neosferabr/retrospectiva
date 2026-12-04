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
4. **Consentimento.** Uma conversa de grupo é de várias pessoas. Antes de sugerir
   postar algo do modo `grupo` (com nomes), lembre a pessoa de combinar com o grupo.
   Para redes sociais, recomende o modo `vitrine` (padrão, sem nomes).
5. **Nada sai da máquina.** Não suba exportações nem resultados para serviços
   externos, gists, issues ou artefatos públicos.

## Mapa do código

- `retrospectiva/diagnostico.py`: triagem antes de gerar (recusa arquivos gigantes, lê o contexto em agregados).
- `retrospectiva/parsers/`: leem as exportações oficiais (WhatsApp Android e iPhone, Instagram JSON, vCard/CSV).
- `retrospectiva/guardrails/`: léxicos por categoria, normalização, política, auditoria final.
- `retrospectiva/analise/`: transformam dados em 7 stories (contrato por story).
- `retrospectiva/render/template.html`: motor visual dos stories (HTML, CSS e SVG, sem dependências).
- `exemplos/gerar_exemplos.py`: dados 100% fictícios para testes e demos.
- `docs/`: site do GitHub Pages (passo a passo, exemplos, estúdio de templates).

## Comandos

```bash
python3 -m unittest discover -s tests   # testes
make site                               # regera as demos de docs/exemplos
python3 -m retrospectiva whatsapp "<arquivo>" --abrir
```

## Ao contribuir

- Toda nova métrica precisa de: contrato no story, fallback (pular ou substituir) e teste.
- Nenhuma métrica negativa por pessoa ("quem menos fala", "quem some"). Nunca.
- Novos termos de léxico entram com o motivo no PR. Na dúvida, bloqueie.
