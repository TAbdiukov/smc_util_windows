#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv)
{
    const char *path = getenv("SMC_MOCK_EVENTS");
    FILE *file;

    if (!path || argc != 4 || strcmp(argv[1], "/s") ||
        strcmp(argv[2], "/t") || strcmp(argv[3], "0"))
        return 1;
    file = fopen(path, "a");
    if (!file)
        return 1;
    return fputs("shutdown /s /t 0\n", file) == EOF || fclose(file);
}
