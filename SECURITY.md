# Segurança e privacidade

## O que conta como falha de segurança aqui

Além de falhas clássicas (por exemplo, injeção de HTML no arquivo gerado), tratamos como falha
de segurança **qualquer caso em que conteúdo sensível chegue à tela**:

- um palavrão, termo sexual, ofensa, termo político, de drogas ou de violência aparecendo num story;
- um nome de pessoa aparecendo no modo Vitrine;
- telefone, e-mail, CPF, link ou @menção aparecendo no resultado;
- uma semana de luto virando "o momento do ano";
- uma palavra, frase ou emoji de uma pessoa só (ou de menos de 3) virando destaque;
- uma contagem por tema sensível ("8 mensagens de política") no arquivo gerado ou no `--json`;
- um grupo sobre tema sensível (saúde, política) gerando retrospectiva;
- o modo grupo rodando sem `--combinei-com-o-grupo`;
- qualquer dado saindo do computador da pessoa.

## Como reportar

Use o [reporte privado do GitHub](https://github.com/neosferabr/retrospectiva/security/advisories/new).
**Não anexe conversas reais.** Descreva o padrão com dados inventados (por exemplo,
"a grafia `p.o.r.r.a` passa pelo filtro") ou mande um trecho fictício que reproduza o problema.

Respondemos em até 7 dias. Correções de guardrail têm prioridade sobre qualquer outra coisa.

## Versões suportadas

Só a versão mais recente da branch `main`.
