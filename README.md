# 🎬 Studio Claude

Um estúdio de vídeos verticais (Reels, TikTok, Shorts) que **o próprio Claude instala e opera** no seu computador.

Você grava a sua voz. O Claude:
- dirige as cenas (mapa, gráficos, números, emojis, fotos e vídeos em movimento);
- busca fotos e vídeos profissionais grátis quando você não manda os seus;
- põe a legenda palavra por palavra;
- escolhe a música e os efeitos sonoros;
- entrega o vídeo pronto e o texto da postagem com hashtags.

Depois, se quiser mudar alguma coisa, é só pedir: "troca a foto da cena 3", "música mais alegre", "corrige a palavra tal na legenda".

## O que você precisa
- **Claude Code** instalado (é ele quem faz tudo).
- Um computador Windows ou Mac, com uns 3 GB livres.
- Duas contas grátis de fotos (Pexels e Pixabay). O Claude abre as páginas e explica o passo a passo.

Custo: **zero**. Os programas e as músicas são grátis, as fotos vêm de bancos grátis e a transcrição roda no seu computador. O único uso de IA é o do seu próprio Claude.

## Como instalar
No Claude Code, digite:

```
/plugin marketplace add joseluiz2026/studio-claude
/plugin install studio-claude@studio-claude
```

Depois, é só escrever: **configura o Studio Claude**

O Claude instala o que faltar (Python, Node.js, ffmpeg), pede as chaves das fotos, faz algumas perguntas sobre você e a sua marca e monta um vídeo de teste. Leva de 20 a 30 minutos.

## Como usar
- **"abre o Studio Claude"**: abre o painel no navegador. Lá você escreve ou pede o roteiro, grava a voz, põe fotos (opcional) e clica em Produzir.
- **"faz um vídeo sobre…"**: o Claude escreve o roteiro com você e produz o vídeo depois que você gravar.
- **"muda … no vídeo tal"**: o vídeo é refeito com a mudança (dá para desfazer).

## Licenças
- Músicas: domínio público (CC0). A lista com os autores está em `studio/MUSICAS/CREDITOS E LICENCAS.txt`.
- Fotos e vídeos buscados: Pexels e Pixabay, com uso comercial liberado.
- Motor de efeitos sonoros: `sfx`, licença MIT (veja `studio/app/sfx/LICENSE`).
- Motor de vídeo: [Remotion](https://remotion.dev). É grátis para pessoas físicas e empresas com até 3 pessoas; empresas maiores precisam de licença própria em remotion.dev/license.
