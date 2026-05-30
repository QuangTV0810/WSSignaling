#include "sample_common.hpp"

#include <chrono>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <vector>

int64_t nowTimestampMs() {
    using namespace std::chrono;
    return duration_cast<milliseconds>(system_clock::now().time_since_epoch()).count();
}

void appendTimestamp(json& message) {
    message.erase("timestamp");
    message["timestamp"] = nowTimestampMs();
}

void queueJson(SamplePeer* peer, const json& message) {
    if (!peer) {
        return;
    }
    json outgoing = message;
    appendTimestamp(outgoing);
    peer->outgoing.push_back(outgoing.dump());
    if (peer->wsi) {
        lws_callback_on_writable(peer->wsi);
    }
}

void sendRegister(SamplePeer* peer) {
    json msg = {{"type", "register"}, {"device_id", peer->id}, {"token", ""}};
    queueJson(peer, msg);
}

void sendConnect(SamplePeer* peer) {
    queueJson(peer, {{"type", "connect"}, {"device_id", peer->id}, {"connect_to", peer->peerId}});
}

void sendPing(SamplePeer* peer) {
    queueJson(peer, {{"type", "ping"}, {"device_id", peer->id}});
}

void sendOffer(SamplePeer* peer) {
    queueJson(peer,
              {{"type", "offer"},
               {"device_id", peer->id},
               {"session_id", peer->sessionId},
               {"msg", "v=0\\r\\no=- sample-camera-offer\\r\\ns=phase1-offer\\r\\n"}});
}

void sendAnswer(SamplePeer* peer) {
    queueJson(peer,
              {{"type", "answer"},
               {"device_id", peer->id},
               {"session_id", peer->sessionId},
               {"msg", "v=0\\r\\no=- sample-mobile-answer\\r\\ns=phase1-answer\\r\\n"}});
}

void sendTrickle(SamplePeer* peer, const std::string& label) {
    queueJson(peer,
              {{"type", "trickle"},
               {"device_id", peer->id},
               {"session_id", peer->sessionId},
               {"msg", "candidate:1 1 udp 2122260223 192.168.1.10 50" + label + " typ host"}});
}

int sampleCallback(lws* wsi, lws_callback_reasons reason, void* user, void* in, size_t len) {
    auto* peer = static_cast<SamplePeer*>(user);

    switch (reason) {
        case LWS_CALLBACK_CLIENT_ESTABLISHED:
            peer->wsi = wsi;
            peer->connected = true;
            std::cout << "[" << peer->id << "] connected\n";
            sendRegister(peer);
            return 0;

        case LWS_CALLBACK_CLIENT_WRITEABLE:
            if (!peer->outgoing.empty()) {
                const std::string text = peer->outgoing.front();
                peer->outgoing.pop_front();

                std::vector<unsigned char> buffer(LWS_PRE + text.size());
                std::memcpy(buffer.data() + LWS_PRE, text.data(), text.size());
                const int written = lws_write(wsi, buffer.data() + LWS_PRE, text.size(), LWS_WRITE_TEXT);
                if (written < 0 || static_cast<size_t>(written) != text.size()) {
                    return -1;
                }
                std::cout << "[" << peer->id << "] >> " << text << "\n";
                if (!peer->outgoing.empty()) {
                    lws_callback_on_writable(wsi);
                }
            }
            return 0;

        case LWS_CALLBACK_CLIENT_RECEIVE: {
            std::string text(static_cast<const char*>(in), len);
            std::cout << "[" << peer->id << "] << " << text << "\n";

            try {
                auto msg = json::parse(text);
                const std::string type = msg.value("type", "");
                const int errorCode = msg.value("error_code", 0);

                if (type == "register") {
                    peer->registered = (errorCode == 0);
                    peer->id = msg.value("device_id", peer->id);
                } else if (type == "connect") {
                    if (errorCode == 0) {
                        peer->sessionId = msg.value("session_id", peer->sessionId);
                        std::string msgDeviceId = msg.value("device_id", "");
                        
                        if (msgDeviceId == peer->id) {
                            if (msg.contains("msg") && msg["msg"].is_object()) {
                                peer->connectAcked = true;
                            } else {
                                peer->connectReceived = true;
                            }
                        } else {
                            peer->connectReceived = true;
                            peer->peerId = msgDeviceId;
                        }
                    } else {
                        std::string errorMsg = "unknown error";
                        if (msg.contains("msg") && msg["msg"].is_string()) {
                            errorMsg = msg["msg"].get<std::string>();
                        }
                        std::cerr << "[" << peer->id << "] connect error: " << errorMsg << "\n";
                    }
                } else if (type == "pong") {
                    peer->pongReceived = true;
                } else if (type == "offer") {
                    peer->offerReceived = true;
                    peer->sessionId = msg.value("session_id", peer->sessionId);
                } else if (type == "answer") {
                    peer->answerReceived = true;
                    peer->sessionId = msg.value("session_id", peer->sessionId);
                } else if (type == "trickle") {
                    ++peer->trickleReceived;
                }
            } catch (const std::exception& e) {
                std::cerr << "[" << peer->id << "] invalid JSON: " << e.what() << "\n";
            }
            return 0;
        }

        case LWS_CALLBACK_CLIENT_CONNECTION_ERROR:
            std::cerr << "[" << peer->id << "] connection error";
            if (in && len > 0) {
                std::cerr << ": " << std::string(static_cast<const char*>(in), len);
            }
            std::cerr << "\n";
            peer->closed = true;
            return 0;

        case LWS_CALLBACK_CLIENT_CLOSED:
            std::cout << "[" << peer->id << "] closed\n";
            peer->closed = true;
            return 0;

        default:
            return 0;
    }
}

lws_context* createClientContext() {
    static lws_protocols protocols[] = {
        {kSignalingProtocol, sampleCallback, sizeof(SamplePeer), 4096, 0, nullptr, 0},
        {nullptr, nullptr, 0, 0, 0, nullptr, 0},
    };

    lws_context_creation_info info;
    std::memset(&info, 0, sizeof(info));
    info.port = CONTEXT_PORT_NO_LISTEN;
    info.protocols = protocols;
    info.gid = -1;
    info.uid = -1;

    return lws_create_context(&info);
}

bool connectPeer(lws_context* context, SamplePeer* peer) {
    lws_client_connect_info info;
    std::memset(&info, 0, sizeof(info));
    info.context = context;
    info.address = peer->host.c_str();
    info.port = peer->port;
    info.path = "/";
    info.host = peer->host.c_str();
    info.origin = peer->host.c_str();
    info.protocol = kSignalingProtocol;
    info.pwsi = &peer->wsi;
    info.userdata = peer;

    return lws_client_connect_via_info(&info) != nullptr;
}

SignalingConfig loadSignalingConfig(const std::string& path) {
    SignalingConfig config;
    std::ifstream input(path);
    if (!input) {
        std::cerr << "[sample] config not found: " << path << ", use default " << config.host << ":" << config.port << "\n";
        return config;
    }

    try {
        auto root = json::parse(input);
        auto signaling = root.value("signaling", json::object());
        config.host = signaling.value("host", config.host);
        config.port = signaling.value("port", config.port);
    } catch (const std::exception& e) {
        std::cerr << "[sample] config parse failed: " << e.what() << ", use default " << config.host << ":"
                  << config.port << "\n";
    }
    return config;
}
