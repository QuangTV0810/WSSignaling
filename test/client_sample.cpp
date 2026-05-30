#include "sample_common.hpp"

#include <cstdlib>
#include <iostream>

int main(int argc, char** argv) {
    SamplePeer client;
    const SignalingConfig signaling = loadSignalingConfig();
    client.id = argc > 1 ? argv[1] : "mobile-001";
    client.peerId = argc > 2 ? argv[2] : "camera-001";
    client.host = argc > 3 ? argv[3] : signaling.host;
    client.port = argc > 4 ? std::atoi(argv[4]) : signaling.port;

    lws_set_log_level(LLL_ERR | LLL_WARN | LLL_NOTICE, nullptr);

    lws_context* context = createClientContext();
    if (!context) {
        std::cerr << "[client] failed to create context\n";
        return 1;
    }
    if (!connectPeer(context, &client)) {
        std::cerr << "[client] failed to connect\n";
        lws_context_destroy(context);
        return 1;
    }

    bool connectSent = false;
    bool answerSent = false;
    bool trickleSent = false;
    int ticks = 0;

    while (!client.closed && ticks++ < 800) {
        lws_service(context, 50);

        if (client.registered && !connectSent) {
            sendConnect(&client);
            connectSent = true;
        }

        if (client.registered && (nowTimestampMs() - client.lastPingTime > 30000)) {
            sendPing(&client);
            client.lastPingTime = nowTimestampMs();
        }

        if (client.offerReceived && !answerSent) {
            sendAnswer(&client);
            answerSent = true;
        }

        if (client.offerReceived && !trickleSent) {
            sendTrickle(&client, "01");
            sendTrickle(&client, "02");
            trickleSent = true;
        }

        if (client.connectAcked && client.offerReceived && client.trickleReceived >= 2) {
            std::cout << "[client] flow OK. Connect, offer and trickle completed.\n";
            break;
        }
    }

    lws_context_destroy(context);
    return client.offerReceived && client.trickleReceived >= 2 ? 0 : 1;
}
