#include <stdio.h>
#include <string.h>
int main(int argc, char **argv) {
    if(argc!=2 || strcmp(argv[1],"wing-local-child")) return 21;
    puts("WING_CHILD_STDOUT");
    fputs("WING_CHILD_STDERR\n", stderr);
    return 0;
}
