# 8BitDo GBros — Firmware customizado para Guitarra e Bateria do Guitar Hero World Tour (Wii)

Firmware alternativo para o adaptador **8BitDo GBros** que faz o adaptador reconhecer e
mapear corretamente a **guitarra** e a **bateria** do *Guitar Hero World Tour* (Wii), expondo-as
como um controle de **console** e de **PC** — a **guitarra** pronta para o **Stage Tour**
(Switch 2 e PC) e para o **Clone Hero** (PC); a **bateria**, **apenas no PC** (Clone Hero).

- **Firmware principal (use este):** [`firmware/patched_switch_2.57.dat`](firmware/patched_switch_2.57.dat) — versão **v2.57**
- **Firmware base:** 8BitDo oficial **v2.28** (`firmware/gbros_2.28_original.dat`)
- **Versão interna do patch:** **257**

> ## A v2.57 é o build principal — um único arquivo, os dois modos
>
> Grave a **v2.57** e troque apenas a **chave física** do adaptador:
>
> | Jogo | Plataforma | Chave do GBros | Como o host vê |
> |---|---|---|---|
> | **Stage Tour** | **Nintendo Switch 2** | `S` (Switch mode) | Pro Controller (`057e:2009`) |
> | **Stage Tour** | **PC** | `X` (XInput) | Xbox 360 (`045e:028e`) |
> | **Clone Hero** | **PC** | `X` (XInput) | Xbox 360 (`045e:028e`) |
>
> O **Stage Tour** ([stagetour.com](https://stagetour.com)) roda no **Switch 2** (modo Switch /
> Pro Controller) **e** no **PC** (modo XInput). A **mesma firmware** cobre os dois — e também o
> **Clone Hero** no PC. Não há build separado por plataforma.
>
> **Instrumentos:** a **guitarra** funciona no **Stage Tour** (Switch 2 e PC) e no **Clone Hero**
> (PC). A **bateria** funciona **apenas no PC (Clone Hero)** — o **Stage Tour não aceita** a
> bateria de 5 pads do GH:WT.

---

## 1. O que este firmware resolve

O firmware oficial do GBros não reconhece os IDs de extensão da guitarra e bateria do Wii
(ambos `... 01 03`) e não diferencia os dois instrumentos. Este patch:

1. **Intercepta o handshake da extensão** e diferencia guitarra x bateria pelo primeiro
   byte do ID de extensão (`00` = guitarra, `01` = bateria).
2. **Intercepta a rotina de poll** e traduz os bytes crus de cada instrumento para o
   layout de botões/eixos que o builder de report do GBros consome.
3. **Traduz explicitamente cada traste/pad/botão** para botões que o jogo aceita
   (evitando, por exemplo, o traste vermelho cair no gatilho LT, que o jogo ignora).
4. **Remove o "liga/desliga"** que acontecia ao plugar a guitarra em modo Switch
   (*anti-reset*).
5. **Habilita o thumbstick da guitarra** (analógico esquerdo) e coloca o **whammy** no
   **analógico direito X**.

Resultado: a **guitarra** funcionando como **Pro Controller** (Switch, para o **Stage Tour**) e
como controle **Xbox 360 / XInput** no PC (**Stage Tour** e **Clone Hero**); a **bateria**
funcionando **apenas no PC** (**Clone Hero**), pois o **Stage Tour não aceita** a bateria de
5 pads do GH:WT.

---

## 2. Requisitos

### Hardware
- **8BitDo GBros** (adaptador com porta de extensão Wii).
- **Guitarra** e/ou **bateria** do *Guitar Hero World Tour* (Wii), plugadas **diretamente**
  na porta Wii do GBros.

### Software (para gravar)
- macOS (testado), Linux ou Windows com Python 3.
- Pacote Python **`hidapi`** (fornece o módulo `hid`) — ver `tools/requirements.txt`.
- Cabo USB para conectar o GBros ao computador.

### Software (para usar)
- **Stage Tour** — https://stagetour.com — em uma destas plataformas:
  - **Nintendo Switch 2** (modo Switch / Pro Controller), ou
  - **PC** (modo XInput / Xbox 360).
- Opcional no **PC**: **Clone Hero** — https://clonehero.net (modo XInput) — **necessário para
  a bateria** (o Stage Tour não a suporta).

---

## 3. Instalação

### 3.1. Instalar a dependência

```bash
python3 -m pip install -r tools/requirements.txt
```

Ou, se preferir instalar direto:

```bash
python3 -m pip install hidapi
```

### 3.2. Colocar o GBros em modo bootloader (update mode)

1. Desconecte o GBros do USB.
2. Segure o **botão de parear (amarelo)** e, **mantendo-o pressionado**, conecte o cabo
   USB. Segure até o dispositivo aparecer.
3. O bootloader aparece como **`2dc8:5750`**.

Você pode confirmar que o bootloader está visível com:

```bash
python3 tools/flash.py
```

Saída esperada: `[BOOTLOADER] 0x2dc8:0x5750 ...` e a versão/serial atual do dispositivo.

> Observação: a **gravação** exige o modo bootloader (segurar o botão de parear amarelo ao
> conectar o cabo). A **leitura** normal do adaptador acontece no modo de uso (Switch/Xbox).

### 3.3. Gravar o firmware (v2.57)

A partir da raiz desta pasta:

```bash
python3 tools/flash.py --flash firmware/patched_switch_2.57.dat
```

O script envia o header, escreve o payload em blocos, envia o encode-id e marca o update
como OK. Ao final deve imprimir **`FLASH CONCLUIDO.`** e o adaptador reinicia.

### 3.4. Verificar

Escolha o modo pela **chave física** do adaptador e monitore os reports HID no macOS:

```bash
python3 tools/monitor.py 90 0x057e:0x2009   # modo Switch (Pro Controller, report 0x30)
python3 tools/monitor.py 90 0x045e:0x028e   # modo XInput (Xbox 360, report 0x14)
```

Use `python3 tools/monitor.py --list` para listar os dispositivos HID caso o VID:PID
esperado não apareça. Depois valide em jogo com o **Stage Tour** (Switch 2 ou PC) ou com o
**Clone Hero** (PC).

### 3.5. Restaurar o firmware original (rollback)

Caso algo dê errado, volte ao firmware oficial v2.28:

1. Entre novamente em **modo bootloader** (segure o botão de parear amarelo ao conectar o
   cabo).
2. Rode:

```bash
python3 tools/flash.py --restore
```

Isso regrava `firmware/gbros_2.28_original.dat`.

---

## 4. Como usar em cada plataforma

A **v2.57** atende os três cenários abaixo com o **mesmo firmware** — só muda a **chave física**
e o host.

### 4.1. Stage Tour no Nintendo Switch 2 (modo Switch)

1. **Chave física do GBros na posição `S`** (Switch mode).
2. **Parear:** no console vá em *Controles → Alterar ordem dos controles (Change Grip/Order)*;
   **segure o botão amarelo** do GBros até o **LED azul piscar rápido**; ao parear, o LED azul
   fica **fixo**. O Switch 2 vê o adaptador como **Pro Controller** (`057e:2009`).
3. **LED de mapeamento:** **vermelho = Switch Pro**, **verde = GameCube**. Para alternar,
   **segure `L + R + A + B + START`**. Use **vermelho/Switch Pro**.
4. Plugue a **guitarra** GH:WT na **porta de extensão Wii** do GBros.
   Com a v2.48+ o "liga/desliga" ao plugar não acontece mais (anti-reset).
5. Abra o **Stage Tour** e escolha o modo guitarra (Lead/Groove/Arcade). Os **5 trastes**, o
   **strum** e o **whammy** respondem.

> **Bateria:** não há suporte a bateria no modo Switch / Stage Tour — o jogo **não aceita** a
> bateria de 5 pads do GH:WT. Use a bateria **apenas no PC**, via **Clone Hero** (§4.3).
>
> **Problema conhecido (cabo):** com o **cabo USB** o console mostra "sincronizado" mas
> **não registra o controle**. Use **Bluetooth** por enquanto.

### 4.2. Stage Tour no PC (modo XInput)

1. **Chave física do GBros na posição `X`** (XInput/Windows).
2. **Cabo:** conecte o GBros ao PC por USB (o SO vê como **Xbox 360**).
   **Sem fio (Bluetooth):** pressione o **Home** para ligar, **segure o botão de parear por
   ~2 s** até o LED piscar rápido e pareie o `8BitDo GBros Adapter`.
3. O sistema reconhece como **Xbox 360 / XInput** (`045e:028e`).
4. Abra o **Stage Tour** (https://stagetour.com) e mapeie o controle se necessário. O adaptador
   entrega a guitarra como um controle XInput padrão, com o **whammy** no **analógico direito X**.

### 4.3. Clone Hero no PC (modo XInput)

1. Repita os passos **1–3 do §4.2** (mesmo modo `X`, mesmo `045e:028e`).
2. Abra o **Clone Hero** (https://clonehero.net) e mapeie o controle se necessário.
   Mapeamento recomendado: **Verde→A, Vermelho→B, Amarelo→Y, Azul→X, Laranja→LB**,
   strum **↑/↓→D-Pad ↑/↓**, **Plus→Start**, **Minus→Back**, **Whammy→analógico direito X**.

> **É aqui que a bateria funciona.** O **Clone Hero** (no PC) aceita a **bateria** de 5 pads do
> GH:WT — no **Stage Tour** ela **não** é suportada. Mapeamento da bateria na §5.

---

## 5. Mapeamento de botões

### Guitarra
| Entrada (guitarra GH:WT) | Saída |
|---|---|
| Traste Verde | **A** |
| Traste Vermelho | **B** |
| Traste Amarelo | **Y** |
| Traste Azul | **X** |
| Traste Laranja | **LB** / **L** |
| Strum para cima | **D-Pad ↑** |
| Strum para baixo | **D-Pad ↓** |
| Botão Plus | **Start** / **Plus** |
| Botão Minus | **Back / Select** / **Minus** |
| Thumbstick da guitarra | **Analógico ESQUERDO** (X/Y) |
| **Whammy** | **Analógico DIREITO X** (eixo `RX`) |

> **Whammy (estado atual — v2.57):** o whammy fica no **analógico direito X**, **centrado** no
> repouso e indo para a **esquerda** quando a alavanca é puxada:
> - **Switch (Stage Tour):** repouso `2048` (centro) → fundo `0` (extremo esquerdo);
> - **PC/XInput (Stage Tour e Clone Hero):** repouso `0` (centro) → fundo `-32768`.
>
> No **Clone Hero**, mapeie a **Whammy** para o eixo do analógico direito (Right Stick X), se
> necessário.

> **Nomes dos botões no Switch:** em modo Pro Controller, os nomes físicos dos trastes
> seguem o padrão do Pro Controller (Y/X/B/A trocam de posição em relação ao Xbox). O
> **whammy** e o **thumbstick** ficam nos mesmos analógicos nos dois modos.

### Bateria

> **Somente no PC (Clone Hero / modo XInput).** O **Stage Tour não aceita** a bateria de 5 pads
> do GH:WT, portanto não há suporte a bateria no Switch 2.

| Entrada (bateria GH:WT) | Saída |
|---|---|
| Pad Verde | **A** |
| Pad Vermelho | **B** |
| Címbalo Amarelo | **Y** |
| Pad Azul | **X** |
| Címbalo Laranja | **LB** |
| **Pedal (Bass)** | **RB** |
| Botão B+ | **Start** |
| Botão B− | **Back** |
| **Analógico (SX/SY)** | **D-Pad** (esq / dir / cima / baixo) |

No analógico da bateria, o centro fica em `0x20` com uma zona morta de `±8`
(`0x18..0x28`); diagonais acionam dois sentidos ao mesmo tempo.

---

## 6. Limitações conhecidas

- **A bateria funciona apenas no PC (Clone Hero).** O **Stage Tour não aceita** a bateria de
  5 pads do GH:WT (não há kit legado suportado), portanto não há suporte a bateria no Switch 2.
- **Tilt (inclinar a guitarra para soltar o Star Power) não funciona.** O sensor de tilt
  era o acelerômetro do **Wiimote** — a guitarra em si não tem acelerômetro. Como o GBros
  lê apenas a extensão, o tilt é fisicamente impossível por esse caminho.
  **Alternativa:** usar o botão **Minus** (mapeado como *Back/Select*) para ativar o Star
  Power no Clone Hero.
- **Touch strip (barra de toque) da guitarra GH:WT não é suportado.** O byte do report da
  extensão que carrega o touch strip (byte 2, `TB`) não é lido pelo handler do firmware.
- O firmware foi pensado para **guitarra e bateria**; outros acessórios de Wii não são
  alvo deste patch.
- Se Cima/Baixo do analógico da bateria vierem invertidos em relação ao stick físico, o
  mapeamento pode ser ajustado (inversão de polaridade do eixo Y).

---

## 7. Notas técnicas

- **MCU:** GD32F1xx (ARM Cortex-M3, Thumb-2). Flash com páginas de 1 KB.
- **IDs USB do GBros:** bootloader `2dc8:5750`; Switch `057e:2009`; **Xbox/XInput
  `045e:028e`**.
- **Formato `.dat`:** header de 28 bytes (`version u32`, `destination_addr u32`,
  `payload_len u32`, `pid u32` + 12 bytes reservados) seguido do payload **cifrado**
  (cifra "GD32" do 8BitDo).
- **Cifra:** o payload só é aceito pelo bootloader se estiver cifrado. A ferramenta
  **8CryptDo** é usada para decifrar o firmware oficial e recifrar o patch.
- **Endereço-base do payload:** `0x08003400`.
- **Builder de report:** o **Switch** (`0x08006FCC`) e o **XInput** (`0x08006C8C`) consomem o
  mesmo *word* de eixos do handler da guitarra, na ordem
  `axes[0]=esq. X`, `axes[1]=esq. Y`, `axes[2]=dir. X`, `axes[3]=dir. Y`. Por isso o whammy
  aparece no **analógico direito X** nos **dois** modos.

> Para mais detalhes de engenharia reversa (endereços, hooks, cadeia de patches), veja
> [AGENTS.md](AGENTS.md).

---

## 8. Estrutura da pasta

```
gbros-ghwt-firmware/
├── README.md                          # este arquivo (usuário final)
├── AGENTS.md                          # guia de bootstrap p/ agentes (gravação)
├── LICENSE                            # licença MIT
├── firmware/
│   ├── patched_switch_2.57.dat        # ★ build principal (v2.57 — Switch + PC)
│   ├── patched_guitar_2.46.dat        # build antigo (só XInput / 2.46)
│   └── gbros_2.28_original.dat        # firmware oficial de fábrica (rollback)
└── tools/
    ├── flash.py                       # gravador (protocolo eBitDo / fwupd, via HID)
    ├── monitor.py                     # monitor de reports HID para validação
    └── requirements.txt               # dependência Python (hidapi)
```

> O repo versiona apenas o **build principal (2.57)**, o build antigo **2.46** e o **firmware
> de fábrica (2.28)**. Os **builds intermediários** (`patched_switch_2.4x/2.5x.dat`) **não** são
> versionados — veja `.gitignore`.

---

## 9. Créditos e referências (projetos de código aberto)

Este firmware só foi possível graças a projetos e documentação de terceiros:

### Engenharia reversa da criptografia de firmware
- **[8CryptDo](https://github.com/aeromodes/8cryptdo)** — AeroModes (MIT). Documentação e
  ferramenta de decifragem/recifragem do firmware 8BitDo (cifra "GD32"). Usado para
  decifrar o firmware oficial e cifrar o patch. Inclui `cryptdo8.py`.
- **[fwupd/8bitdo-firmware](https://github.com/fwupd/8bitdo-firmware)** — catálogo/arquivo
  de firmwares oficiais da 8BitDo (origem do firmware base v2.28).

### Protocolo de gravação (bootloader)
- **[fwupd](https://github.com/fwupd/fwupd)** — Richard Hughes e colaboradores
  (LGPL-2.1-or-later). O protocolo eBitDo de atualização de firmware (`fu-ebitdo-device.c`,
  `ebitdo.rs`) foi a base do `flash.py` (o qual foi portado para HID para funcionar no
  macOS, onde a interface do bootloader é HID e não pode ser reivindicada via libusb).

### Download de firmware oficial
- **`8bitdo-firmware.py`** — Florian "floe" Echtler (GPL-3.0-or-later), baseado no post
  [Firmware update 8bitdo](https://ladis.cloud/blog/posts/firmware-update-8bitdo.html).
  Usado para baixar firmwares oficiais da 8BitDo.
- **[8BitDo Support](https://support.8bitdo.com/)** — fonte oficial de firmwares.

### Documentação dos acessórios de Wii
- **[Wiibrew — Wiimote/Extension Controllers](https://wiibrew.org/wiki/Wiimote/Extension_Controllers)**
  — documentação do protocolo de extensão do Wiimote (handshake I²C, IDs de extensão) e
  dos layouts de dados da guitarra e bateria do Guitar Hero World Tour.

### Firmware / ferramentas de 8BitDo
- **[libusb/hidapi](https://github.com/libusb/hidapi)** — biblioteca HID usada pelo
  `flash.py` e `monitor.py` (pacote Python `hidapi`).

### Jogos
- **[Stage Tour](https://stagetour.com)** — RedOctane. Jogo-alvo principal: roda no **Nintendo
  Switch 2** (modo Switch / Pro Controller) e no **PC** (XInput), e foi onde a guitarra e o
  whammy foram validados.
- **[Clone Hero](https://clonehero.net)** — jogo usado para validar o mapeamento no PC.

---

## 10. Aviso

Este é um firmware **não oficial**, modificado a partir do firmware de fábrica da 8BitDo.
A gravação é feita por sua conta e risco. Mantenha sempre o firmware original
(`firmware/gbros_2.28_original.dat`) para poder restaurar com `--restore`. As licenças dos
projetos de terceiros citados acima pertencem aos seus respectivos autores.

---

## 11. Licença

Este projeto é distribuído sob a **licença MIT** — veja o arquivo [`LICENSE`](LICENSE).
Copyright (c) 2026 Gabriel Lopes.

**Componentes de terceiros:**

- `tools/flash.py` é um port para HID, do protocolo eBitDo, baseado no
  [fwupd](https://github.com/fwupd/fwupd) (**LGPL-2.1-or-later**). Por ser derivado desse
  código, esse arquivo é distribuído sob **LGPL-2.1-or-later**.
- `tools/monitor.py`, os patches de firmware e a documentação são originais, sob **MIT**.
- As ferramentas/projetos referenciados (8CryptDo, fwupd/8bitdo-firmware, hidapi) mantêm
  suas próprias licenças (MIT, LGPL-2.1-or-later e MIT, respectivamente).
