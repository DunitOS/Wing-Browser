#include "DunitAudioEndpoint.h"
extern "C" bool fixture_install_endpoint(int fd)
{
    return WebCore::installDunitAudioServiceEndpoint(fd);
}
extern "C" void fixture_retire_endpoint()
{
    WebCore::retireDunitAudioServiceEndpoint();
}
extern "C" GstElement* fixture_new_sink()
{
    return WebCore::createDunitAudioServiceSink();
}
