// Finder may start us in any working directory. Resolve the executable inside the bundle.
#include <mach-o/dyld.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    uint32_t len = 0;
    _NSGetExecutablePath(NULL, &len);
    char *buf = malloc(len);
    if (!buf || _NSGetExecutablePath(buf, &len)) return 1;
    char *path = realpath(buf, NULL);
    if (!path || !strrchr(path, '/')) return 1;
    *strrchr(path, '/') = '\0';
    if (chdir(path) || chdir("../Resources")) {
        perror("AGE Studio resources");
        return 1;
    }
    char **args = calloc((size_t)argc + 6, sizeof(char *));
    if (!args) return 1;
    args[0] = realpath("python/bin/python3.12", NULL);
    args[1] = "-I";
    args[2] = "-B";
    args[3] = "-u";
    args[4] = realpath("launch.py", NULL);
    if (!args[0] || !args[4]) return 1;
    for (int i = 1; i < argc; ++i) args[4+i] = argv[i];
    execv(args[0], args);
    perror("AGE Studio runtime");
    return 1;
}
