# AGENTS.md — guia de bootstrap para agentes

Este documento permite a **qualquer agente** (humano ou IA) criar um **build novo**, aplicar/gravar
o patch no **8BitDo GBros** e configurar o adaptador no **Switch** e no **PC** — sem precisar
reconstruir todo o conhecimento de engenharia reversa.

- Contexto operacional completo e detalhes de RE: [HANDOVER.md](HANDOVER.md).
- Notas técnicas profundas: [.work/re-switch-notes.md](.work/re-switch-notes.md).
- Visão do usuário final: [README.md](README.md).

Todos os comandos assumem a **raiz do repo** (`gbros-ghwt-firmware/`).

---

## 0. Regras de ouro (leia antes de mexer)

1. **Base de flash = `0x08003400`**; RAM base = `0x20000000`; CPU ARM Cortex-M3 (Thumb-2).
2. **Cadeia de patches é sequencial:** `payload_248 → 250 → 252 → 253 → 254 → 255 → 256 → 257`. Cada script
   **valida os bytes de entrada** e aborta com `unexpected bytes` se a base não for a esperada. Não pule etapas.
3. **Nunca grave sem round-trip verificado** e sem backup do firmware de fábrica
   (`firmware/gbros_2.28_original.dat` → rollback com `--restore`).
4. **Não mude o contrato de RAM** (ex.: `0x20000011` = MODO; `0x20000012`; `0x2000028C`;
   `0x200003B4`). Ver [HANDOVER.md §5](HANDOVER.md).
5. Todo patch novo deve ser: **(a)** um script reprodutível em `.work/`, **(b)** de **mesmo
   tamanho** do trecho substituído (não desloca o layout da página), **(c)** verificado por
   disassembly (`--check`/`disarm.py`) antes de cifrar.
6. **A criptografia importa:** o bootloader só aceita payload **cifrado** na variante **`gd32`**.

---

## 1. Setup

```bash
python3 -m pip install -r tools/requirements.txt      # hidapi (módulo `hid`)
python3 -m pip install capstone                        # só para RE/--check (não p/ gravar)
```

IDs USB do GBros:

| Modo | VID:PID | Uso |
|---|---|---|
| Bootloader (update mode) | `2dc8:5750` | **gravar** firmware (`tools/flash.py`) |
| Switch (Pro Controller) | `057e:2009` | validar/mapear (`tools/monitor.py`) |
| Xbox / XInput | `045e:028e` | validar o modo Clone Hero/PC |

---

## 2. Criar um build novo (receita)

Fluxo: **decifrar → patch (`.bin`) → cifrar → round-trip → gravar**.

### 2.1. Partir de um `.dat` (decifrar para `.bin`)

```bash
python3 .work/8cryptdo/cryptdo8.py decrypt firmware/patched_switch_2.57.dat -c gd32 -o .work/payload_257.bin
```

> O `.dat` = header de **28 bytes** + payload **cifrado**. O `.bin` é **só o payload**.
> `decrypt` **não aceita `-a`** (só o `encrypt` aceita).

### 2.2. Aplicar os patches (operam no `.bin`)

Ordem da cadeia (cada um assume o estado do anterior):

```bash
# 248 (base já decifrada) -> 250 (mapa Verde/Vermelho) -> 252 (whammy dir. X) -> 253 (navstick esq.)
#   -> 254 (whammy dir. Y) -> 255 (whammy volta p/ dir. X) -> 256 (amplia o curso) -> 257 (inverte a direção)
python3 .work/patch_guitar_map.py      .work/payload_248.bin .work/payload_250.bin
python3 .work/patch_whammy.py          .work/payload_250.bin .work/payload_252.bin
python3 .work/patch_navstick.py        .work/payload_252.bin .work/payload_253.bin
python3 .work/patch_whammy_axis.py     .work/payload_253.bin .work/payload_254.bin
python3 .work/patch_whammy_rightx.py   .work/payload_254.bin .work/payload_255.bin
python3 .work/patch_whammy_amp.py      .work/payload_255.bin .work/payload_256.bin
python3 .work/patch_whammy_amp_left.py .work/payload_256.bin .work/payload_257.bin
```

> **Anti-reset** (se a base ainda não tiver): `python3 .work/patch_antireset.py <in.bin> <out.bin>`
> → neutraliza a cadeia de reset (evita o "liga/desliga" ao plugar a guitarra em modo Switch).

Para um **patch novo**, crie um script em `.work/` seguindo o modelo dos existentes
(`PATCH = [(flash_addr, bytes_esperados, bytes_novos)]`, validando a entrada). Depois **verifique**
o que vai ser escrito com `--check` (quando existir) ou:

```bash
python3 .work/disarm.py .work/payload_257.bin <addr_ini> <addr_fim>
```

> **⚠️ Lacuna conhecida:** os *hooks + a página nova* (o coração do patch guitarra/bateria) foram
> feitos manualmente e **não têm script reproduzível**. A fonte-da-verdade é `.work/patched.bin`
> (= `patched_guitar_2.46.dat` decifrado) ou `.work/payload_248.bin`. Para partir da **v2.28** do
> zero seria preciso reimplementar esse trecho.

### 2.3. Cifrar de volta para `.dat` (com bump de versão)

```bash
python3 .work/8cryptdo/cryptdo8.py encrypt .work/payload_257.bin \
    -c gd32 -v 257 -a 0x08003400 -o firmware/patched_switch_2.57.dat
```

- `-v <versao>`: versão interna (ex.: `257`). **Bumpe a cada patch.**
- `-a 0x08003400`: endereço-base (sempre).
- `-c gd32`: cifra GD32 (a do GBros).

### 2.4. Verificar (round-trip) — **obrigatório antes de gravar**

```bash
python3 .work/8cryptdo/cryptdo8.py decrypt firmware/patched_switch_2.57.dat -c gd32 -o .work/verify257.bin
cmp .work/payload_257.bin .work/verify257.bin && echo "round-trip OK"
```

---

## 3. Gravar no GBros

### 3.1. Entrar em modo bootloader (update mode)
1. Desconecte o GBros do USB.
2. **Segure o botão de parear (amarelo)** e, mantendo pressionado, **conecte o cabo USB**.
3. O bootloader aparece como `2dc8:5750`.

Confirme (probe):
```bash
python3 tools/flash.py
```
Esperado: `[BOOTLOADER] 0x2dc8:0x5750 ...` + versão/serial. Se disser "NAO encontrado", repita o passo 2.

### 3.2. Gravar
```bash
python3 tools/flash.py --flash firmware/patched_switch_2.57.dat
```
Deve terminar com **`FLASH CONCLUIDO.`** e o adaptador reinicia.

### 3.3. Rollback (voltar ao de fábrica)
```bash
# com o GBros em bootloader:
python3 tools/flash.py --restore      # regrava firmware/gbros_2.28_original.dat
```

---

## 4. Validar no Mac, sem console (captura HID)

```bash
python3 tools/monitor.py --list                 # listar HID (VID:PID, interface, usage)
python3 tools/monitor.py 90 0x057e:0x2009       # modo Switch (report 0x30)
python3 tools/monitor.py 90 0x045e:0x028e       # modo XInput (report 0x14)
```

A interface correta é `usage_page=0x0001, usage=0x0004` (interface 0). Aperte trastes/strum/botões
durante a captura e confira o mapeamento (tabela completa em [HANDOVER.md §4](HANDOVER.md)).

---

## 5. Configuração no Nintendo Switch (modo Switch)

1. **Switch físico na posição `S`** (Switch mode). A posição `X` é o XInput/Windows.
2. **Parear:** no console vá em *Controles → Alterar ordem dos controles (Change Grip/Order)*;
   **segure o botão amarelo** do GBros até o **LED azul piscar rápido**; ao parear, o LED azul
   fica **fixo**. O Switch 2 vê o adaptador como **Pro Controller** (`057e:2009`).
3. **LED de mapeamento:** **vermelho = Switch Pro**, **verde = GameCube**. Para alternar,
   **segure `L + R + A + B + START`**. (Use **vermelho/Switch Pro** para o patch.)
4. **Botões:** o **botão vermelho (Home)** = botão HOME; o **botão verde (star)** = *Capture*.
5. **Instrumentos:** plugue a **guitarra** (ou bateria) GH:WT na **porta de extensão Wii** do GBros.
   Com a firmware v2.48+ o "liga/desliga" não acontece mais (anti-reset).
6. Em jogo: **Stage Tour** (modo Switch). O **whammy** aparece no **analógico direito X**
   (centrado no repouso; puxar a alavanca vai para a **esquerda**); o **thumbstick** da guitarra
   funciona no **analógico esquerdo** (navegação de menu). Ver §2 do
   [HANDOVER.md](HANDOVER.md) para o que cada versão entrega.

> **Histórico do whammy:** v2.52/2.53 puseram-no no **direito X** (curso curto, não respondia);
> a v2.54 tentou o **direito Y** (eixo errado); a v2.55 voltou ao **direito X**, a v2.56 ampliou o
> curso e a **v2.57** (atual) inverteu a direção — validado no Stage Tour (Switch) e no PC.

> **Problema conhecido (cabo):** com o **cabo USB** o console mostra "sincronizado" mas **não
> registra o controle**. Use **Bluetooth** por enquanto. Investigue em [HANDOVER.md §7](HANDOVER.md).

---

## 6. Configuração no PC (Clone Hero / XInput)

1. **Switch físico na posição `X`** (XInput/Windows).
2. **Cabo:** conecte o GBros ao PC por USB (**ligado** por USB, o Windows vê como Xbox 360).
   **Sem fio (Bluetooth):** pressione o **Home** para ligar, **segure o botão de parear por ~2 s**
   até o LED piscar rápido e pareie o `8BitDo GBros Adapter` nas configurações de Bluetooth do SO.
3. O sistema reconhece como **Xbox 360 / XInput** (`045e:028e`).
4. Abra o **Clone Hero** (https://clonehero.net) e mapeie o controle se necessário.
   Mapeamento alvo (ver [README.md §4](README.md)): Verde→**A**, Vermelho→**B**, Amarelo→**Y**,
   Azul→**X**, Laranja→**LB**, strum ↑=**D-Pad ↑** / ↓=**D-Pad ↓**, Plus→**Start**, Minus→**Back**.

---

## 7. Onde está a verdade (mapa de arquivos)

| Caminho | O quê |
|---|---|
| `firmware/patched_switch_2.57.dat` | **build atual** (v2.57 — whammy no direito X, p/ a esquerda; validado no Switch e no PC) |
| `firmware/gbros_2.28_original.dat` | fábrica (rollback) |
| `.work/payload_248.bin` | base com hooks + página + anti-reset (início da cadeia reproduzível) |
| `.work/payload_250/252/253/254/255/256/257.bin` | etapas da cadeia (mapa → whammy → navstick → …) |
| `.work/patch_*.py` | scripts reprodutíveis (cada um valida a entrada) |
| `.work/8cryptdo/cryptdo8.py` | cifra/decifra GD32 |
| `.work/disarm.py`, `.work/diff.py` | RE (disassembly / diff) |
| `tools/flash.py`, `tools/monitor.py` | gravar / validar |
| `HANDOVER.md`, `.work/re-switch-notes.md` | documentação técnica completa |

---

## 8. Troubleshooting rápido

| Sintoma | Solução |
|---|---|
| `flash.py` → "bootloader 2dc8:5750 NAO encontrado" | Não está em update mode: segure o **botão amarelo** ao conectar o cabo. |
| `monitor.py` abre a interface errada | Filtre `usage_page=0x0001, usage=0x0004` (interface 0). |
| GBros "liga/desliga" ao plugar a guitarra | Cadeia de reset disparando → confira **anti-reset** (`0x0800b5dc == 70 47`). |
| Patch aborta com `unexpected bytes` | Base de entrada errada: use a etapa anterior da cadeia (`248 → 250 → 252 → 253 → 254`). |
| `.dat` gerado mas o bootloader recusa | Payload não cifrado ou cifrado como "yichip" → refaça com `-c gd32`. |
| Divergência no round-trip (`cmp` falha) | `encrypt`/`decrypt` fora de sincronia — confira `-a 0x08003400` e a versão. |
