#include <stdio.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2 || strcmp(argv[1], "wing-local-child")) return 21;
    if (puts("WING_CHILD_STDOUT") < 0 || fputs("WING_CHILD_STDERR\n", stderr) < 0) return 22;
    return 0;
}
