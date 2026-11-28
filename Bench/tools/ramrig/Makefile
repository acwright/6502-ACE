# RAMRIG: the firmware (RAMRIG.md, *The firmware*). `make` builds all four builds; `make proof` runs rigcheck.py;
# `make flash-normal` (or flash-inject, flash-fixed, flash-alternate) is the upload command, for the bench only.
BIN     ?= $(HOME)/.platformio/packages/toolchain-atmelavr/bin
CC      = $(BIN)/avr-gcc
OBJCOPY = $(BIN)/avr-objcopy
OBJDUMP = $(BIN)/avr-objdump
SIZE    = $(BIN)/avr-size
BUILDS  ?= normal inject fixed alternate
PORT    ?= /dev/cu.usbmodem*

all: $(BUILDS:%=build/%/ramrig.hex)

build/%/ramrig.S: gen.py busmodel.py ../scoperom/scoperom.bin ../scoperom/build/scoperom.lbl
	python3 gen.py --build $* --out $@

build/%/ramrig.elf: build/%/ramrig.S
	$(CC) -mmcu=atmega2560 -nostartfiles -nostdlib -Wa,-adhlns=build/$*/ramrig.lst -o $@ $<
	$(OBJDUMP) -d $@ > build/$*/ramrig.dis
	$(SIZE) $@

build/%/ramrig.hex: build/%/ramrig.elf
	$(OBJCOPY) -O ihex -R .eeprom $< $@

proof: all
	python3 rigcheck.py

# Written out for the bench; nothing here runs it. The Mega's bootloader (stk500v2) at 115200 baud.
flash-%: build/%/ramrig.hex
	$(HOME)/.platformio/packages/tool-avrdude/avrdude -C $(HOME)/.platformio/packages/tool-avrdude/avrdude.conf \
	  -p atmega2560 -c wiring -P $(PORT) -b 115200 -D -U flash:w:$<:i

clean:
	rm -rf build/normal build/inject build/fixed build/alternate

.PRECIOUS: build/%/ramrig.S build/%/ramrig.elf
.PHONY: all proof clean
