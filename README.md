<div align="center">

# Retrospectiva

**Seu ano em 7 stories.** A retrospectiva do seu grupo de WhatsApp, do seu Instagram ou da sua agenda.<br>
Feita no seu computador. Sem expor ninguém.

[![Testes](https://github.com/neosferabr/retrospectiva/actions/workflows/ci.yml/badge.svg)](https://github.com/neosferabr/retrospectiva/actions/workflows/ci.yml)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-5A3CF0)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-1C1A24)
![Zero dependências](https://img.shields.io/badge/depend%C3%AAncias-0-FF2E93)
![Feito no Brasil](https://img.shields.io/badge/feito%20no-Brasil-009C3B)

[**Ver exemplos**](https://neosferabr.github.io/retrospectiva/#moods) · [**Passo a passo**](https://neosferabr.github.io/retrospectiva/#passo-a-passo) · [**Estúdio de templates**](https://neosferabr.github.io/retrospectiva/estudio/)

<a href="https://neosferabr.github.io/retrospectiva/"><img src="docs/img/capa.png" alt="Página da Retrospectiva com um story do mood Galera: O grupo que nunca dorme." width="820"></a>

</div>

---

Todo fim de ano chegam as retrospectivas das plataformas. Mas o que marcou o seu ano foi o grupo da família, a galera do futebol, o condomínio, a dupla que conversa todo dia. **A Retrospectiva transforma a exportação oficial dessas conversas em 7 stories animados**, prontos para postar, com guardrails para que ninguém se arrependa do que foi postado.

- **Três fontes:** grupos e conversas do WhatsApp (Android e iPhone), o que você salvou e curtiu no Instagram, e a sua agenda de contatos.
- **Sete moods:** Família, Galera, Trabalho, Dupla, Comunidade, Curadoria e Agenda. O mood é detectado sozinho.
- **Zero servidor:** Python puro, sem dependências. Seu arquivo nunca sai do computador.
- **Guardrails em 4 camadas:** palavrão, sexo, ofensa, política, drogas e violência nunca viram story. Luto e briga nunca viram destaque.

## Crie a sua

### Com o Claude (o jeito mais fácil)

1. Exporte a conversa: no grupo, **⋮ › Mais › Exportar conversa › Sem mídia** (Android) ou **nome do grupo › Exportar conversa** (iPhone). Deixe o arquivo em Downloads.
2. Abra o app do Claude no computador, na aba **Code**.
3. Cole:

```text
Clone https://github.com/neosferabr/retrospectiva, entre na pasta e use a skill criar-retrospectiva com o arquivo "Conversa do WhatsApp com NOME DO GRUPO" que está nos meus Downloads. Modo vitrine.
```

O projeto já vem com instruções para o Claude ([`CLAUDE.md`](CLAUDE.md)) e com a skill [`criar-retrospectiva`](.claude/skills/criar-retrospectiva/SKILL.md). Elas proíbem que o Claude abra suas mensagens: quem lê o arquivo é o programa, localmente. O Claude só vê o resumo já filtrado.

Instruções de exportação para Instagram e agenda: [passo a passo completo](https://neosferabr.github.io/retrospectiva/#passo-a-passo).

### No terminal

```bash
git clone https://github.com/neosferabr/retrospectiva.git
cd retrospectiva
python3 -m retrospectiva whatsapp ~/Downloads/"Conversa do WhatsApp com Os Brabos.zip" --abrir
```

```bash
# Antes de gerar: entenda o grupo (tamanho, período, mood provável, % de temas sensíveis)
python3 -m retrospectiva diagnostico ~/Downloads/chat.zip

# Família, com primeiros nomes, liberando "amém"
python3 -m retrospectiva whatsapp chat.zip --mood familia --modo grupo --combinei-com-o-grupo --liberar religiao --abrir

# Instagram (exportação em JSON) e agenda (.vcf ou .csv)
python3 -m retrospectiva instagram ~/Downloads/instagram-voce.zip --abrir
python3 -m retrospectiva contatos ~/Downloads/contatos.vcf --abrir
```

| Opção | O que faz |
|---|---|
| `--modo vitrine` | Padrão. Nenhum nome aparece. Para postar nas redes. |
| `--modo grupo` | Primeiros nomes, só em fatos positivos. Para mandar no próprio grupo. Exige `--combinei-com-o-grupo`. |
| `--mood` | Força `familia`, `galera`, `trabalho`, `dupla` ou `comunidade`. |
| `--liberar` | Libera `religiao` e/ou `alcool`. Nenhuma outra categoria é liberável. |
| `--ano` | Ano da retrospectiva (padrão: o mais recente da conversa). |
| `--mostrar-contas` | Instagram: mostra os @ que você mais salvou (ocultos por padrão). |
| `limpar` | Subcomando: apaga as retrospectivas geradas em `saida/`. |
| `diagnostico` | Subcomando: triagem do arquivo e do contexto, sem gerar nada. |
| `--json` | Imprime um resumo agregado (útil para agentes). |

O resultado é um único `.html` em `saida/`, que roda offline. Pause no story e tire print, ou use **Tela cheia** e grave a tela.

## Fluxo alternativo: salvos do Instagram via Muse

Um caminho **separado** do pipeline acima, com outra fonte e outra técnica: os posts salvos são coletados pelo Muse (Meta) e entregues como um resumo anônimo (sem @, sem link, sem legenda). Aqui **não existe lista de temas pronta**: os temas e a persona nascem das hashtags de cada pessoa, em qualquer idioma, e os slides só existem se os dados dela os sustentam.

```bash
python3 -m muse saved-2026-summary.json --cobertura "325 de 335"   # saida/muse/conteudo.md + stats.json + rotulos.json
python3 exemplos/muse_perfis.py                                    # 9 perfis fictícios para testar
```

Atenção: a **coleta passa pela nuvem** (conector do Muse), ao contrário do fluxo local. Guia completo: [`docs/muse/`](docs/muse/index.html) ou [neosferabr.github.io/retrospectiva/muse](https://neosferabr.github.io/retrospectiva/muse/).

## Os 7 stories

Todo mood conta a mesma história, nesta ordem, e cada story tem um contrato: os dados de que precisa, o mínimo para aparecer e o plano B.

| # | Story | Pergunta | Se faltar dado |
|---|---|---|---|
| 1 | Abertura | É o nosso grupo? | sempre aparece |
| 2 | O número | Quanto a gente conversou? | sempre aparece |
| 3 | O ritmo | Como a gente funciona? | pulado com < 300 mensagens |
| 4 | A voz | Como a gente fala? | troca bordões por emojis |
| 5 | O momento | O que marcou o ano? | pula semanas de luto ou tensão |
| 6 | A personalidade | Quem somos juntos? | sempre aparece |
| 7 | O resumo | O que eu posto? | sempre aparece |

## Guardrails

Grupo de WhatsApp tem de tudo. A regra é simples: **na dúvida, bloqueia.**

0. **Triagem antes de ler.** O `diagnostico` olha só a embalagem: recusa conversas acima de 200 MB de texto e zips suspeitos, ignora fotos e vídeos, e mostra o contexto do grupo em números antes de qualquer story.
1. **Dados pessoais saem primeiro.** Telefone, e-mail, CPF, CNPJ, CEP, links e @menções são apagados antes de qualquer conta.
2. **Mensagem sensível sai inteira** dos tops, bordões e momentos. Os léxicos em português são normalizados contra acentos, letras repetidas e leetspeak (`porraaa`, `p0rr4`, `pqp`).
3. **Ninguém é exposto.** Uma palavra, frase ou emoji só vira destaque se foi usado por pelo menos 3 pessoas (2 numa dupla). Nomes nunca viram "palavra do ano". No modo Vitrine, nenhum nome aparece. Não existe métrica negativa por pessoa ("quem menos fala", "quem some"). Trabalho não ranqueia ninguém.
4. **Auditoria final.** Tudo o que vai para a tela é varrido de novo. Se algo escapou, a geração falha (código de saída 3) e nada é gravado.

Grupos que existem por causa de um tema sensível (mais de 15% de política, saúde, sexo ou drogas, como um grupo de pacientes ou de militância) **não geram**: a retrospectiva revelaria algo sobre quem participa, mesmo sem nomes. E o resultado nunca diz quantas mensagens eram de cada tema sensível, só o total filtrado.

| Bloqueado sempre | Liberável | Cuidado (nunca vira destaque) |
|---|---|---|
| palavrões, sexo, ofensas e bullying, política, drogas e apostas, violência | religião, bebida | luto e saúde, brigas, dinheiro |

Os léxicos são arquivos de texto abertos em [`retrospectiva/guardrails/lexicos/`](retrospectiva/guardrails/lexicos/). Achou um termo faltando? [Abra uma issue](https://github.com/neosferabr/retrospectiva/issues/new/choose).

## Privacidade, ética e LGPD

A conversa é de todo mundo do grupo, não só sua. Leia o [**PRIVACIDADE.md**](PRIVACIDADE.md): quem trata os dados, dados sensíveis, direitos de quem participa e o caminho com o Claude.

- O arquivo exportado é lido só no seu computador. Não existe servidor.
- O HTML final contém só agregados que passaram nos guardrails e no anonimato mínimo, nunca mensagens.
- Nomes só no modo grupo, com combinado explícito (`--combinei-com-o-grupo`). Comunidade é sempre vitrine.
- Os @ que você salvou no Instagram ficam ocultos por padrão: são dados de outras pessoas.
- Se você usar o Claude, o modelo roda na nuvem da Anthropic e lê a saída agregada. Quer zero IA no caminho? Use o terminal.
- Terminou? Apague a exportação original e rode `python3 -m retrospectiva limpar`.
- Tem menor de idade no grupo? Não poste fora dele.

## Estrutura

```text
retrospectiva/
  parsers/      WhatsApp (Android/iPhone, pt/en), Instagram JSON, vCard/CSV
  guardrails/   léxicos, normalização, política de categorias, auditoria
  analise/      dados → 7 stories, um contrato por story
  render/       template.html: motor visual (HTML + CSS + SVG, sem dependências)
exemplos/       gerador de conversas 100% fictícias
tests/          parsers, guardrails e ponta a ponta
docs/           site (GitHub Pages), demos e estúdio de templates
```

```bash
python3 -m unittest discover -s tests   # testes
make site                               # regera as demos do site
```

## Feito pela Neosfera

A [Neosfera](https://github.com/neosferabr) é uma consultoria de inovação. A Retrospectiva é um presente para o Brasil e uma amostra de como a gente trabalha:

1. **Intenção antes de tela.** Cada mood nasce de uma intenção e de uma lista de cuidados.
2. **Contrato por story.** O que cada story precisa, o mínimo e o plano B. Nada de tela vazia, nada de dado inventado.
3. **Privacidade por padrão.** Processamento local, Vitrine como padrão.
4. **Segurança em camadas.** Léxicos auditáveis e uma auditoria que pode dizer não.
5. **Prova por teste.** Conversas fictícias cheias de palavrão, política e um luto, e testes que provam que nada disso chega à tela.
6. **Código aberto.** Copie, adapte, melhore.

Quer contribuir? Leia o [CONTRIBUTING.md](CONTRIBUTING.md). Gostou? Deixe uma ⭐ e marque **@neosfera** quando postar a sua.

## Licença

[MIT](LICENSE) © 2026 Neosfera. WhatsApp e Instagram são marcas de seus donos; este projeto não tem relação com eles.
