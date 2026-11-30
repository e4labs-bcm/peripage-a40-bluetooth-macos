# PeriPage A40 Bluetooth para macOS

Use a impressora térmica **PeriPage A40 diretamente no painel de impressão do macOS**, sem cabo e sem precisar abrir o aplicativo PeriPage no celular.

O instalador cria a impressora **PeriPage_A4** no sistema e adiciona uma ponte local que converte os trabalhos do driver oficial em uma transmissão Bluetooth compatível com a A40.

> Este projeto resolve especificamente o caso em que a PeriPage aparece no Bluetooth do Mac, mas não aparece como impressora utilizável em `Command-P`.

## Download do instalador

### [Baixar PeriPage-A40-Bluetooth-Installer.pkg](https://github.com/e4labs-bcm/peripage-a40-bluetooth-macos/releases/download/v1.0.0/PeriPage-A40-Bluetooth-Installer.pkg)

- Versão: **1.0.0**
- Tamanho: aproximadamente **15 MB**
- SHA-256: `9d2da1f0a9580bb9f4cc68766194474bfcddfa571f128cc3ac455ee1f13a0424`

## Antes de instalar

1. Ligue a PeriPage A40 e coloque papel.
2. No Mac, abra **Ajustes do Sistema > Bluetooth**.
3. Pareie o dispositivo chamado `PeriPage_A40`.
4. Desconecte a impressora do aplicativo PeriPage no celular. O celular não pode manter a conexão Bluetooth enquanto o Mac imprime.
5. Confirme que a impressora continua ligada e próxima do Mac.

## Instalação passo a passo

1. Baixe o arquivo `.pkg` no link acima.
2. Como o pacote ainda não possui uma assinatura Developer ID de instalador, clique nele com o botão direito e escolha **Abrir**.
3. Confirme a abertura e siga as etapas do Instalador do macOS.
4. Digite a senha de administrador quando o macOS solicitar.
5. Em Macs Apple Silicon, o instalador verifica o Rosetta 2 e tenta instalá-lo se necessário. O filtro oficial da PeriPage é Intel.
6. Se aparecer uma solicitação de acesso ao Bluetooth para **PeriPage Bluetooth Bridge**, clique em **Permitir**.
7. Ao terminar, abra **Ajustes do Sistema > Impressoras e Scanners** e confirme que **PeriPage_A4** está presente.

Não é necessário instalar Python, `pip`, Homebrew ou executar comandos no Terminal.

## Como imprimir corretamente

1. Abra o PDF ou a imagem.
2. Pressione `Command-P`.
3. Selecione **PeriPage_A4**.
4. Para documentos, selecione o tamanho de papel correto, normalmente **A4**.
5. Escolha **Ajustar à página** ou **Imprimir imagem inteira**.
6. Não use **Preencher página** se não quiser cortar o topo, a base ou as laterais.
7. Clique em **Imprimir** e aguarde. Uma página A4 pode levar cerca de 30 segundos para ser transmitida.

O processamento é local: o documento passa pelo CUPS do macOS, pela ponte em `127.0.0.1:9101` e então pelo Bluetooth. Nenhum documento é enviado à internet.

## O que o instalador configura

- Driver oficial PeriPage A40 e arquivo PPD.
- Fila CUPS `PeriPage_A4`, definida como impressora padrão.
- Aplicativo invisível **PeriPage Bluetooth Bridge** em `/Applications`.
- Inicialização automática da ponte no login.
- Python 3.9 e PyObjC embutidos no aplicativo.
- Detecção automática de uma impressora pareada cujo nome contenha `PeriPage` ou `A40`.
- Divisão de páginas longas em blocos de até 255 linhas, limite necessário para o firmware Bluetooth.
- Controle de fluxo usando o MTU RFCOMM informado pelo macOS.
- Intensidade térmica média para reduzir falhas em páginas densas.
- Avanço final automático em trabalhos pequenos para não cortar o rodapé.
- Migração da versão de desenvolvimento anterior, evitando duas pontes usando a mesma porta.

## Solução de problemas

### A impressora não aparece em `Command-P`

- Confirme que a instalação terminou sem erro.
- Procure **PeriPage_A4**, não apenas `PeriPage_A40`.
- Abra **Ajustes do Sistema > Impressoras e Scanners** e confirme a fila.
- Execute o instalador novamente para recriar a fila, se necessário.

### O trabalho termina no Mac, mas nada sai no papel

- Verifique se a A40 está ligada, com papel e pareada ao Mac.
- Feche o aplicativo PeriPage no celular ou desligue temporariamente o Bluetooth do celular.
- Aguarde alguns segundos após ligar a impressora; a ponte tenta abrir o canal RFCOMM até três vezes.
- Se uma impressão anterior foi desligada ou interrompida no meio, segure o botão até a impressora apagar, espere cinco segundos e ligue novamente. Esse reinício limpa o raster incompleto mantido pelo firmware.

### A imagem sai cortada no começo ou no fim

- Use **Ajustar à página**, não **Preencher página**.
- Confirme o tamanho e a orientação do papel.
- O instalador já acrescenta avanço final aos trabalhos pequenos; cortes laterais ou enquadramento incorreto normalmente vêm da opção de escala do aplicativo.

### A impressão apresenta faixas ou listras

- Confirme que está usando a versão 1.0.0 ou posterior.
- Reinstale o pacote para remover uma ponte de desenvolvimento antiga.
- Mantenha o celular desconectado da impressora.
- Evite desligar a impressora enquanto o trabalho estiver em andamento.

### Onde ficam os registros

Os registros técnicos ficam em:

```text
~/Library/Logs/peripage-bridge.log
~/Library/Logs/peripage-bridge.stdout.log
~/Library/Logs/peripage-bridge.stderr.log
```

O arquivo `peripage-last-job.bin`, quando presente na mesma pasta, contém o último fluxo bruto recebido do CUPS e pode conter o conteúdo visual do documento. Não publique esse arquivo ao abrir uma issue.

## Limitações conhecidas

- Suporta a PeriPage A40 com Bluetooth clássico/RFCOMM e driver de 203 dpi usado neste projeto.
- A impressora precisa estar pareada previamente no macOS.
- Apenas um dispositivo pode manter a conexão Bluetooth com a impressora por vez.
- Uma interrupção física no meio de um raster pode exigir desligar e ligar a impressora.
- O pacote é público, mas não possui assinatura Developer ID de instalador.

## Compilação do projeto

O `build.sh` espera:

- Driver oficial instalado em `/Library/Printers/PeriPage`.
- PPD ativo em `/etc/cups/ppd/PeriPage_A4.ppd`.
- Python 3.9 com PyObjC 10.3.2 em `$HOME/.peripage-venv`.

Outro diretório de `site-packages` pode ser informado por `PERIPAGE_SITE_PACKAGES`.

O código deste repositório usa a licença MIT. O filtro `rastertolabel` incluído no instalador de release é um componente oficial assinado por Xiamen iprt Technology e não é relicenciado por este projeto.
