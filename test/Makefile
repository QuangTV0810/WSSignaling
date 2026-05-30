CXX ?= g++
PKG_CONFIG ?= pkg-config

# ROOT is .. from the test directory to the project root
ROOT := ..
BUILD_DIR := bin
HOST_TARGET := $(BUILD_DIR)/host_sample
CLIENT_TARGET := $(BUILD_DIR)/client_sample

# Use the nlohmann/json submodule include directory
JSON_INC := $(ROOT)/3rd/json/include

CXXFLAGS ?= -std=c++17 -Wall -Wextra -O2
CXXFLAGS += -I$(JSON_INC)
LWS_CFLAGS := $(shell $(PKG_CONFIG) --cflags libwebsockets 2>/dev/null)
LWS_LIBS := $(shell $(PKG_CONFIG) --libs libwebsockets 2>/dev/null)

.PHONY: all clean prepare

all: prepare $(HOST_TARGET) $(CLIENT_TARGET)

# Create a symlink to the config file so samples can find it in their current dir
# Using .conf as the new config filename
prepare:
	@mkdir -p $(BUILD_DIR)
	@if [ -f ../.conf ] && [ ! -L .conf ]; then \
		ln -sf ../.conf .; \
	fi

$(HOST_TARGET): host_sample.cpp sample_common.cpp sample_common.hpp
	$(CXX) $(CXXFLAGS) $(LWS_CFLAGS) host_sample.cpp sample_common.cpp -o $@ $(LWS_LIBS)

$(CLIENT_TARGET): client_sample.cpp sample_common.cpp sample_common.hpp
	$(CXX) $(CXXFLAGS) $(LWS_CFLAGS) client_sample.cpp sample_common.cpp -o $@ $(LWS_LIBS)

clean:
	rm -rf $(BUILD_DIR)
	@# Only remove the symlink, never the actual file
	@if [ -L .conf ]; then rm -f .conf; fi
