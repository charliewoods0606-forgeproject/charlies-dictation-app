/* Tiny launcher so macOS sees "Local Dictation" (not "python") when it asks
   for Microphone and Accessibility permission. It starts Python in-process. */
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>

#ifndef PYHOME
#error PYHOME
#endif

int main(int argc, char **argv) {
    setenv("PYTHONHOME", PYHOME, 1);
    setenv("PYTHONUNBUFFERED", "1", 1);
    setenv("HF_HUB_OFFLINE", "1", 1);  /* models are on disk; nothing leaves the Mac */
    void *h = dlopen(PYHOME "/lib/libpython3.12.dylib", RTLD_NOW | RTLD_GLOBAL);
    if (!h) { fprintf(stderr, "%s\n", dlerror()); return 1; }
    int (*py_main)(int, char **) = (int (*)(int, char **))dlsym(h, "Py_BytesMain");
    if (!py_main) { fprintf(stderr, "no Py_BytesMain\n"); return 1; }
    char *args[] = {argv[0], "-c",
        "import site, sys; site.addsitedir('" SITEPKG "'); sys.path.insert(0, '" PROJECT "');"
        "from dictation.app import main; main()", NULL};
    return py_main(3, args);
}
