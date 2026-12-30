#include "config.h"
#include "SharedMemory.h"
#include <wtf/RefPtr.h>
#include <array>
#include <algorithm>
#include <cstdio>

int main()
{
    std::array<uint8_t,4097> data{};
    for (size_t i=0;i<data.size();++i) data[i]=(i*19+5)%251;
    auto handle=WebCore::SharedMemoryHandle::createCopy(data, WebCore::SharedMemoryProtection::ReadOnly);
    if(!handle||handle->size()!=data.size())return 1;
    auto map=WebCore::SharedMemory::map(WTF::move(*handle),WebCore::SharedMemoryProtection::ReadOnly);
    if(!map||map->size()!=data.size()||!std::ranges::equal(map->span(),data))return 2;
    handle.reset();
    if(!std::ranges::equal(map->span(),data))return 3;
    data.fill(0);
    for(size_t i=0;i<data.size();++i)if(map->span()[i]!=(i*19+5)%251)return 4;
    map=nullptr;
    auto unsupported=WebCore::SharedMemoryHandle::createCopy(data,WebCore::SharedMemoryProtection::ReadWrite);
    if(unsupported)return 5;
    std::puts("WPE_SEALED_SHAREDMEMORY_REAL_CREATE_MAP_CLOSE_PASS");
    return 0;
}
