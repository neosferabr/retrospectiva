---
name: criar-retrospectiva
description: Cria a retrospectiva do ano em 7 stories a partir de uma conversa exportada do WhatsApp, dos salvos e curtidas do Instagram ou da agenda de contatos, rodando o pipeline local com guardrails. Use quando a pessoa pedir "crie minha retrospectiva", "faz o wrapped do meu grupo", "retrospectiva do meu Instagram", "retrospectiva da minha agenda" ou mencionar um arquivo "Conversa do WhatsApp com ...".
---

# Criar retrospectiva

Você está ajudando uma pessoa a gerar a própria retrospectiva. O pipeline roda
localmente. Seu papel é encontrar o arquivo, fazer as escolhas certas com ela,
rodar o comando e explicar o resultado. **Você nunca lê o conteúdo bruto da
exportação**: só nomes de arquivo e a saída agregada do pipeline.

## 0. Combinar a privacidade (uma vez, antes de tudo)

Diga, em duas ou três frases curtas, antes de rodar qualquer coisa sobre dados reais:
- o arquivo é lido só no computador dela; você (o Claude) só vê números e palavras já filtrados;
- mesmo assim, o que você lê vai para a nuvem da Anthropic; quem quiser zero IA no caminho pode usar o terminal (passo a passo no site);
- a conversa é de todo mundo do grupo: o padrão é o modo vitrine, sem nomes.

## 1. Preparar o ambiente

Confirme que está na raiz do repositório (existe `retrospectiva/__init__.py`).
Se não estiver, clone:

```bash
git clone https://github.com/neosferabr/retrospectiva.git && cd retrospectiva
```

Confirme `python3 --version` (3.9 ou mais novo). Não há dependências para instalar.

## 2. Achar o arquivo

Se a pessoa não deu o caminho, procure só pelos nomes, nunca abra os arquivos:

```bash
ls -t ~/Downloads | grep -iE "conversa do whatsapp|whatsapp chat|instagram|\.vcf$|contacts|contatos" | head -20
```

- WhatsApp: `Conversa do WhatsApp com <grupo>.txt` ou `.zip` (Android) / `.zip` com `_chat.txt` (iPhone).
- Instagram: `instagram-<usuario>-<data>.zip` exportado em **JSON**.
- Agenda: `.vcf` (iPhone, Android, Google) ou `.csv` do Google Contatos.

Se não houver arquivo, mostre o passo a passo de exportação:
https://neosferabr.github.io/retrospectiva/#passo-a-passo

## 3. Diagnosticar antes de gerar (WhatsApp)

Sempre rode a triagem primeiro. Ela olha a embalagem do arquivo, recusa arquivos
gigantes ou suspeitos antes de ler, e devolve só agregados sobre o contexto:

```bash
python3 -m retrospectiva diagnostico "<arquivo>" --json
```

Use o resultado para conversar com a pessoa antes de gerar:
- `viavel: false` → explique o motivo e pare (pouca conversa, ano errado, grupo sobre tema sensível).
- `temas_sensiveis.tema_dominante` preenchido → o grupo existe por causa de um dado sensível (saúde, política...). Explique que, para proteger quem participa, não dá para gerar, e pare. Sem contornos.
- código `4` → arquivo recusado (grande demais, zip suspeito, sem `.txt`). Explique e peça outra exportação.
- `contexto.confianca: baixa` → confirme o mood com a pessoa ("parece galera, mas tem pistas de trabalho").
- `recomendacoes` e `avisos` → traduza em perguntas curtas (ano, modo, liberar religião).
- Zip com muita mídia → sugira exportar "Sem mídia" da próxima vez (o pipeline só lê o texto).

## 4. Combinar as escolhas (WhatsApp)

Pergunte só o que mudar o resultado. Padrões sensatos:

- **Modo**: `vitrine` (padrão, sem nomes, para postar) ou `grupo` (primeiros nomes, para mandar no próprio grupo). Comunidade é sempre vitrine.
  O modo `grupo` exige `--combinei-com-o-grupo`. Pergunte "você já combinou com o grupo que vai usar os nomes?" e só passe a flag se a resposta for sim, nas palavras dela.
- **Menores**: se ela vai postar fora do grupo, pergunte se há menores de idade no grupo. Se houver, recomende não postar fora dele.
- **Mood**: detectado automaticamente (familia, galera, trabalho, dupla, comunidade). Só force com `--mood` se a pessoa discordar.
- **Liberar**: `--liberar religiao` (comum em família: "amém") e/ou `--liberar alcool`. Só se a pessoa pedir. Palavrões, sexo, política, drogas, violência e ofensas **não** são liberáveis.

## 5. Gerar

```bash
python3 -m retrospectiva whatsapp "<arquivo>" --modo vitrine --json --abrir
python3 -m retrospectiva instagram "<arquivo.zip>" --json --abrir   # @ ocultos; --mostrar-contas só se ela pedir
python3 -m retrospectiva contatos "<arquivo.vcf>" --json --abrir
```

Códigos de saída: `0` ok · `1` dados insuficientes ou arquivo errado · `2` arquivo não encontrado · `3` **auditoria barrou** (algo sensível tentou chegar à tela) · `4` arquivo ou grupo recusado (grande demais, suspeito ou sobre tema sensível) · `5` modo grupo sem `--combinei-com-o-grupo`.

Se der `3`: explique que a trava de segurança funcionou, não tente contornar, e sugira o modo `vitrine` ou abrir uma issue (sem anexar dados).

## 6. Explicar o resultado

Use apenas o JSON impresso e o arquivo `saida/*.json` (já filtrado). Conte em poucas linhas:
o mood e o perfil, quantos stories, o que os guardrails tiraram (contagens, nunca conteúdo)
e onde está o HTML. Dicas para postar: pausar e tirar print, ou **Tela cheia** e gravar a tela.
Hashtag: a que aparece no story de resumo. Marque @neosfera.

Mostre os `avisos` que o comando devolve. Se for modo `grupo`, lembre: é para mandar no próprio grupo, nunca em rede social.

Para conferir o resultado, use os números do `--json`. Não tire capturas de tela de uma retrospectiva real sem a pessoa pedir.

Ao terminar, lembre: a exportação original tem tudo, sem filtro (inclusive fotos e áudios de outras pessoas); ela deve apagá-la quando terminar. Ofereça `python3 -m retrospectiva limpar` para apagar os resultados.

## Nunca

- Ler, resumir ou citar mensagens, contatos ou posts da exportação.
- Editar `retrospectiva/guardrails/lexicos/` para destravar uma geração.
- Enviar arquivos da pessoa para qualquer serviço externo.
- Passar `--combinei-com-o-grupo` ou `--mostrar-contas` sem a pessoa pedir.
- Contornar uma recusa por tema sensível (código 4).
- Usar a retrospectiva para avaliar, ranquear ou vigiar pessoas (funcionários, alunos, clientes).
