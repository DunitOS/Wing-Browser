#include <unistd.h>
int dunit_scoped_link_probe(void);
int main(void)
{
    int result=dunit_scoped_link_probe();
    if(result)return result;
    static const char mark[]="DUNIT_POSIX_PIC_SHARED_PASS no grant; real local packet vectors\n";
    return write(1,mark,sizeof mark-1)==sizeof mark-1?0:8;
}
