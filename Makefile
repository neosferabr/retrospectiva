.PHONY: teste exemplos site muse-exemplos muse-bundle

teste:
	python3 -m unittest discover -s tests

exemplos:
	python3 exemplos/gerar_exemplos.py

# Regera as retrospectivas de demonstração publicadas no site (docs/exemplos)
site: exemplos
	python3 -m retrospectiva whatsapp "exemplos/dados/Conversa do WhatsApp com Os Brabos.txt" --saida docs/exemplos --nome-arquivo galera
	python3 -m retrospectiva whatsapp "exemplos/dados/Conversa do WhatsApp com Família Souza.txt" --saida docs/exemplos --nome-arquivo familia
	python3 -m retrospectiva whatsapp "exemplos/dados/Conversa do WhatsApp com Time Produto.txt" --saida docs/exemplos --nome-arquivo trabalho
	python3 -m retrospectiva whatsapp "exemplos/dados/Conversa do WhatsApp com Ana e Bia.txt" --saida docs/exemplos --nome-arquivo dupla
	python3 -m retrospectiva whatsapp "exemplos/dados/Conversa do WhatsApp com Edifício Jacarandá.txt" --saida docs/exemplos --nome-arquivo comunidade
	python3 -m retrospectiva instagram exemplos/dados/instagram-exemplo.zip --mostrar-contas --saida docs/exemplos --nome-arquivo instagram
	python3 -m retrospectiva contatos exemplos/dados/contatos-exemplo.vcf --saida docs/exemplos --nome-arquivo agenda
	rm -f docs/exemplos/*.json

# Perfis fictícios do fluxo Muse (para testar a adaptação a cada contexto)
muse-exemplos:
	python3 exemplos/muse_perfis.py exemplos/dados/muse

muse-bundle:
	python3 -m muse.empacotar
