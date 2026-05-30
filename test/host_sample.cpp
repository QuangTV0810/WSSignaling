#include "sample_common.hpp"

#include <cstdlib>
#include <iostream>

int main(int argc, char** argv) {
    SamplePeer host;
    const SignalingConfig signaling = loadSignalingConfig();
    host.id = argc > 1 ? argv[1] : "camera-001";
    host.host = argc > 3 ? argv[3] : signaling.host;
    host.port = argc > 4 ? std::atoi(argv[4]) : signaling.port;

    lws_set_log_level(LLL_ERR | LLL_WARN | LLL_NOTICE, nullptr);

    lws_context* context = createClientContext();
    if (!context) {
        std::cerr << "[host] failed to create context\n";
        return 1;
    }
    if (!connectPeer(context, &host)) {
        std::cerr << "[host] failed to connect\n";
        lws_context_destroy(context);
        return 1;
    }

    bool offerSent = false;
    bool trickleSent = false;
    int doneTicks = 0;

    while (!host.closed) {
        lws_service(context, 50);

        if (host.registered && (nowTimestampMs() - host.lastPingTime > 30000)) {
            sendPing(&host);
            host.lastPingTime = nowTimestampMs();
        }

        if (host.connectReceived && !offerSent) {
            sendOffer(&host);
            offerSent = true;
        }

        if (host.answerReceived && !trickleSent) {
            sendTrickle(&host, "11");
            sendTrickle(&host, "12");
            trickleSent = true;
        }

        if (host.answerReceived && host.trickleReceived >= 2 && trickleSent && host.outgoing.empty()) {
            if (++doneTicks < 10) {
                continue;
            }
            std::cout << "[host] flow OK. SDP answer and ICE candidates received.\n";
            break;
        }
    }

    lws_context_destroy(context);
    return host.answerReceived ? 0 : 1;
}
