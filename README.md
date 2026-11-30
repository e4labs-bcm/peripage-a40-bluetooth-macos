# PeriPage A40 Bluetooth para macOS

Este projeto gera um instalador único para adicionar a impressora **PeriPage_A4** ao painel de impressão do macOS e encaminhar os trabalhos para uma PeriPage A40 pareada por Bluetooth clássico.

## Download

[Baixar o instalador PeriPage A40 Bluetooth v1.0.0](https://github.com/e4labs-bcm/peripage-a40-bluetooth-macos/releases/download/v1.0.0/PeriPage-A40-Bluetooth-Installer.pkg)

## O instalador inclui

- Driver oficial PeriPage A40 e PPD.
- Aplicativo de ponte Bluetooth autossuficiente.
- Python 3.9 e PyObjC embutidos; não requer `pip` ou Homebrew.
- Inicialização automática no login.
- Criação da fila CUPS `PeriPage_A4`, definida como impressora padrão.
- Detecção automática de uma impressora pareada cujo nome contenha `PeriPage` ou `A40`.
- Divisão segura de páginas longas em blocos de até 255 linhas.
- Avanço final para trabalhos pequenos, evitando corte no rodapé.

## Requisitos

- macOS 13 ou posterior.
- PeriPage A40 previamente pareada em Ajustes do Sistema > Bluetooth.
- Rosetta 2 em Macs Apple Silicon, pois o filtro oficial do fabricante é Intel. O instalador tenta instalar Rosetta automaticamente se necessário.
- O aplicativo PeriPage do celular deve estar desconectado durante a impressão pelo Mac.

## Uso

Depois da instalação, abra um PDF ou imagem, pressione `Command-P`, escolha **PeriPage_A4** e use **Ajustar à página**. Evite a opção **Preencher**, que pode cortar as bordas.

## Arquivos gerados

- `PeriPage-A40-Bluetooth-Installer.pkg`: instalador final.
- `build.sh`: recria o pacote a partir dos componentes instalados neste Mac.

O pacote não possui assinatura de instalador Developer ID. No primeiro uso, talvez seja necessário clicar com o botão direito no `.pkg`, escolher **Abrir** e confirmar.

## Compilação

O `build.sh` espera que o driver oficial já esteja instalado em `/Library/Printers/PeriPage` e que um ambiente Python 3.9 com PyObjC 10.3.2 exista em `$HOME/.peripage-venv`. Outro diretório de `site-packages` pode ser informado pela variável `PERIPAGE_SITE_PACKAGES`.

O código deste repositório usa a licença MIT. O filtro `rastertolabel` incluído no instalador de release é um componente oficial assinado por Xiamen iprt Technology e não é relicenciado pelo projeto.
