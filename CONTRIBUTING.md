# Como contribuir

Obrigado por querer melhorar a Retrospectiva. Toda contribuição passa por três perguntas:
**isso expõe alguém? isso tira algo do computador da pessoa? isso tem teste?**

## Antes de tudo: nunca use conversas reais

Issues, PRs, testes e prints **nunca** podem conter conversas, contatos ou exportações reais,
nem anonimizados à mão. Para reproduzir um problema, use ou estenda o gerador fictício em
[`exemplos/gerar_exemplos.py`](exemplos/gerar_exemplos.py). Se o problema é de formato
(por exemplo, um cabeçalho de data diferente), descreva o formato com dados inventados.

## Rodando localmente

```bash
git clone https://github.com/neosferabr/retrospectiva.git
cd retrospectiva
python3 -m unittest discover -s tests
make site   # regera as demos de docs/exemplos
```

Python 3.9+ e nenhuma dependência. Mantenha assim: nada de `pip install` no caminho principal.

## Tipos de contribuição

### Novos termos nos léxicos
- Arquivos em `retrospectiva/guardrails/lexicos/`, um termo por linha.
- `termo` casa a palavra exata (sem acento, minúscula), `termo*` casa o prefixo, e frases com espaço casam a sequência.
- **Explique o motivo no PR.** Diga também se o termo pode gerar falso positivo (nomes próprios, palavras comuns).
- Na dúvida, bloqueie.

### Nova métrica ou story
Toda métrica nova precisa de:
1. **Contrato**: os dados de que precisa e o mínimo para aparecer.
2. **Plano B**: pular ou substituir quando faltar dado.
3. **Teste** em `tests/`.

E nunca: métrica negativa por pessoa ("quem menos fala", "quem some", "quem visualiza e não responde").
Todo destaque textual passa pelo anonimato mínimo (usado por k pessoas distintas), e nenhum arquivo gerado
traz contagem por categoria sensível. Leia o [PRIVACIDADE.md](PRIVACIDADE.md) antes de propor uma métrica.

### Novo formato de exportação
Adicione o parser em `retrospectiva/parsers/` com teste usando texto fictício no próprio arquivo de teste.

### Novo mood ou visual
O motor visual é `retrospectiva/render/template.html` (HTML, CSS e SVG puros). O
[estúdio de templates](https://neosferabr.github.io/retrospectiva/estudio/) mostra o desenho de referência.

## Fluxo

1. Abra uma issue descrevendo a ideia (para mudanças grandes).
2. Faça um fork e uma branch.
3. Garanta que `python3 -m unittest discover -s tests` passa.
4. Abra o PR preenchendo o checklist de privacidade.

Ao participar, você concorda com o nosso [Código de Conduta](CODE_OF_CONDUCT.md).
