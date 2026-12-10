# Build with the ps2dev toolchain (docker image ps2dev/ps2dev):  make
EE_BIN = HELLO.ELF
EE_OBJS = main.o
EE_CFLAGS += -O1 -g

all: $(EE_BIN)

clean:
	rm -f $(EE_BIN) $(EE_OBJS)

include $(PS2SDK)/samples/Makefile.pref
include $(PS2SDK)/samples/Makefile.eeglobal
