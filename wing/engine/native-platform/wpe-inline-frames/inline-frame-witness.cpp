#include "config.h"
#include "DunitInlineMessage.h"
#include <sys/socket.h>
#include <array>
#include <algorithm>
#include <cstdio>

int main() {
    int pair[2];
    if(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK,0,pair))return 1;
    GError *error=nullptr;
    auto* a=g_socket_new_from_fd(pair[0],&error);
    if(!a)return 2;
    auto* b=g_socket_new_from_fd(pair[1],&error);
    if(!b)return 3;
    g_socket_set_blocking(a,FALSE);g_socket_set_blocking(b,FALSE);
    std::array<uint8_t,4096> out{};
    if(IPC::receiveDunitInlineMessage(b,out,nullptr,&error)!=-1
        ||!g_error_matches(error,G_IO_ERROR,G_IO_ERROR_WOULD_BLOCK))return 4;
    g_clear_error(&error);
    std::array<uint8_t,48> body{};
    std::array<uint8_t,4096-sizeof(IPC::MessageInfo)> maxBody{};
    for(size_t i=0;i<body.size();++i)body[i]=(i*7+1)%251;
    for(size_t i=0;i<maxBody.size();++i)maxBody[i]=(i*11+23)%251;
    IPC::MessageInfo first(body.size(),0), second(maxBody.size(),0);
    if(IPC::sendDunitInlineMessage(a,first,body,nullptr,&error)!=static_cast<gssize>(sizeof first+body.size()))return 5;
    if(IPC::sendDunitInlineMessage(a,second,maxBody,nullptr,&error)!=4096)return 6;
    if(IPC::receiveDunitInlineMessage(b,out,nullptr,&error)!=static_cast<gssize>(sizeof first+body.size())
        ||!std::ranges::equal(std::span(out).subspan(sizeof first,body.size()),body))return 7;
    if(IPC::receiveDunitInlineMessage(b,out,nullptr,&error)!=4096
        ||!std::ranges::equal(std::span(out).subspan(sizeof second),maxBody))return 8;
    std::puts("WPE_MESSAGEINFO_INLINE_FRAMING_PASS");
    IPC::MessageInfo withAttachment(body.size(),1);
    if(IPC::sendDunitInlineMessage(a,withAttachment,body,nullptr,&error)!=-1
        ||!g_error_matches(error,G_IO_ERROR,G_IO_ERROR_NOT_SUPPORTED))return 9;
    g_clear_error(&error);
    if(IPC::receiveDunitInlineMessage(b,out,nullptr,&error)!=-1
        ||!g_error_matches(error,G_IO_ERROR,G_IO_ERROR_WOULD_BLOCK))return 10;
    g_clear_error(&error);
    if(!g_socket_close(a,&error)||IPC::receiveDunitInlineMessage(b,out,nullptr,&error)!=0)return 11;
    g_object_unref(a);g_object_unref(b);
    std::puts("WPE_MESSAGEINFO_ATTACHMENT_REFUSED_EOF_PASS");
    return 0;
}
