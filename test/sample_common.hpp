#pragma once

#include <libwebsockets.h>
#include <nlohmann/json.hpp>

#include <deque>
#include <string>

using json = nlohmann::ordered_json;

constexpr const char* kSignalingProtocol = "isdk-signaling";

struct SignalingConfig {
    std::string host = "127.0.0.1";
    int port = 23002;
};

struct SamplePeer {
    std::string id;
    std::string peerId;
    std::string sessionId;
    std::string host;
    int port;
    lws* wsi = nullptr;
    bool connected = false;
    bool registered = false;
    bool closed = false;
    bool connectReceived = false;
    bool connectAcked = false;
    int64_t lastPingTime = 0;
    bool pongReceived = false;
    bool offerReceived = false;
    bool answerReceived = false;
    int trickleReceived = 0;
    std::deque<std::string> outgoing;
};

int64_t nowTimestampMs();
void queueJson(SamplePeer* peer, const json& message);
void sendRegister(SamplePeer* peer);
void sendConnect(SamplePeer* peer);
void sendPing(SamplePeer* peer);
void sendOffer(SamplePeer* peer);
void sendAnswer(SamplePeer* peer);
void sendTrickle(SamplePeer* peer, const std::string& label);
int sampleCallback(lws* wsi, lws_callback_reasons reason, void* user, void* in, size_t len);
lws_context* createClientContext();
bool connectPeer(lws_context* context, SamplePeer* peer);
SignalingConfig loadSignalingConfig(const std::string& path = "../.conf");
