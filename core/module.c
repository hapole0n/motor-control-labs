/* An empty Python module, so that the library is built and found like any extension. Python calls the functions through ctypes. */
#include <Python.h>
static struct PyModuleDef def = {PyModuleDef_HEAD_INIT, "_core", "drive simulation", -1, NULL, NULL, NULL, NULL, NULL};
PyMODINIT_FUNC PyInit__core(void) { return PyModule_Create(&def); }
