# 8BitDo GBros — Firmware customizado para Guitarra e Bateria do Guitar Hero World Tour (Wii)

Firmware alternativo para o adaptador **8BitDo GBros** que faz o adaptador reconhecer e
mapear corretamente a **guitarra** e a **bateria** do *Guitar Hero World Tour* (Wii),
expondo-as como um controle **XInput (Xbox 360)** — o modo que o **Clone Hero** no macOS
reconhece.

- **Arquivo do firmware:** `firmware/patched_guitar_2.46.dat`
- **Firmware base:** 8BitDo oficial **v2.28** (`firmware/gbros_2.28_original.dat`)
- **Versão interna do patch:** **246** (v2.46)

---

## 1. O que este firmware resolve

O firmware oficial do GBros não reconhece os IDs de extensão da guitarra e bateria do Wii
(ambos `... 01 03`) e não diferencia os dois instrumentos. Este patch:

1. **Intercepta o handshake da extensão** e diferencia guitarra x bateria pelo primeiro
   byte do ID de extensão (`00` = guitarra, `01` = bateria).
2. **Intercepta a rotina de poll** e traduz os bytes crus de cada instrumento para o
   layout de botões/eixos que o builder XInput do GBros consome.
3. **Traduz explicitamente cada traste/pad/botão** para botões que o Clone Hero aceita
   (evitando, por exemplo, o traste vermelho cair no gatilho LT, que o jogo ignora).

Resultado: guitarra e bateria funcionando como controle Xbox 360 (`045e:028e`).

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
- **Clone Hero** — https://clonehero.net

> O firmware foi feito para o **modo Xbox / XInput**. O Clone Hero **não** reconhece o
> adaptador no modo Switch/Pro Controller, por isso o modo XInput é o alvo.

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
> conectar o cabo). A **leitura** normal do adaptador acontece no modo de uso (Xbox/Switch).

### 3.3. Gravar o firmware

A partir da raiz desta pasta:

```bash
python3 tools/flash.py --flash firmware/patched_guitar_2.46.dat
```

O script envia o header, escreve o payload em blocos, envia o encode-id e marca o update
como OK. Ao final deve imprimir **`FLASH CONCLUIDO.`** e o adaptador reinicia.

### 3.4. Verificar

Com o adaptador já no modo Xbox/XInput, monitore os reports HID no macOS:

```bash
python3 tools/monitor.py 90 0x045e:0x028e
```

Use `python3 tools/monitor.py --list` para listar os dispositivos HID caso o VID:PID
esperado não apareça.

Depois abra o **Clone Hero** e mapeie o controle manualmente, se necessário.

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

## 4. Mapeamento de botões

### Guitarra
| Entrada (guitarra GH:WT) | Saída (XInput) |
|---|---|
| Traste Verde | **A** |
| Traste Vermelho | **B** |
| Traste Amarelo | **Y** |
| Traste Azul | **X** |
| Traste Laranja | **LB** |
| Strum para cima | **D-Pad ↑** |
| Strum para baixo | **D-Pad ↓** |
| Botão Plus | **Start** |
| Botão Minus | **Back / Select** |
| Whammy | **Eixo LX** (Left Stick X) |

### Bateria
| Entrada (bateria GH:WT) | Saída (XInput) |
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

## 5. Limitações conhecidas

- **Tilt (inclinar a guitarra para soltar o Star Power) não funciona.** O sensor de tilt
  era o acelerômetro do **Wiimote** — a guitarra em si não tem acelerômetro. Como o GBros
  lê apenas a extensão, o tilt é fisicamente impossível por esse caminho.
  **Alternativa:** usar o botão **Minus** (mapeado como *Back/Select*) para ativar o Star
  Power no Clone Hero.
- O firmware foi pensado para **guitarra e bateria**; outros acessórios de Wii não são
  alvo deste patch.
- Se Cima/Baixo do analógico da bateria vierem invertidos em relação ao stick físico, o
  mapeamento pode ser ajustado (inversão de polaridade do eixo Y).

---

## 6. Notas técnicas

- **MCU:** GD32F1xx (ARM Cortex-M3, Thumb-2). Flash com páginas de 1 KB.
- **IDs USB do GBros:** bootloader `2dc8:5750`; Switch `057e:2009`; **Xbox/XInput
  `045e:028e`**.
- **Formato `.dat`:** header de 28 bytes (`version u32`, `destination_addr u32`,
  `payload_len u32`, `pid u32` + 12 bytes reservados) seguido do payload **cifrado**
  (cifra "GD32" do 8BitDo).
- **Cifra:** o payload só é aceito pelo bootloader se estiver cifrado. A ferramenta
  **8CryptDo** é usada para decifrar o firmware oficial e recifrar o patch.
- **Endereço-base do payload:** `0x08003400`.
- **Resumo do patch (v2.46):**
  - Hook no *handshake* da extensão: se o byte0 do ID for `01` (bateria), força o
    instrumento para o tipo "3" (o caminho do poll passa a diferenciar por tipo).
  - Hook no *poll*: lê 6 bytes da extensão e escolhe o handler (guitarra = tipo 4,
    bateria = tipo 3), escrevendo os buffers de botões (`btns_out`) e eixos (`axes_out`).

---

## 7. Estrutura da pasta

```
gbros-ghwt-firmware/
├── README.md                          # este arquivo
├── LICENSE                            # licença MIT
├── firmware/
│   ├── patched_guitar_2.46.dat        # firmware customizado (v2.46)
│   └── gbros_2.28_original.dat        # firmware oficial de fábrica (rollback)
└── tools/
    ├── flash.py                       # gravador (protocolo eBitDo / fwupd, via HID)
    ├── monitor.py                     # monitor de reports HID para validação
    └── requirements.txt               # dependência Python (hidapi)
```

---

## 8. Créditos e referências (projetos de código aberto)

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

### Jogo
- **[Clone Hero](https://clonehero.net)** — jogo usado para validar o mapeamento.

---

## 9. Aviso

Este é um firmware **não oficial**, modificado a partir do firmware de fábrica da 8BitDo.
A gravação é feita por sua conta e risco. Mantenha sempre o firmware original
(`firmware/gbros_2.28_original.dat`) para poder restaurar com `--restore`. As licenças dos
projetos de terceiros citados acima pertencem aos seus respectivos autores.

---

## 10. Licença

Este projeto é distribuído sob a **licença MIT** — veja o arquivo [`LICENSE`](LICENSE).
Copyright (c) 2026 Gabriel Lopes.

**Componentes de terceiros:**

- `tools/flash.py` é um port para HID, do protocolo eBitDo, baseado no
  [fwupd](https://github.com/fwupd/fwupd) (**LGPL-2.1-or-later**). Por ser derivado desse
  código, esse arquivo é distribuído sob **LGPL-2.1-or-later**.
- `tools/monitor.py`, o patch de firmware e a documentação são originais, sob **MIT**.
- As ferramentas/projetos referenciados (8CryptDo, fwupd/8bitdo-firmware, hidapi) mantêm
  suas próprias licenças (MIT, LGPL-2.1-or-later e MIT, respectivamente).
