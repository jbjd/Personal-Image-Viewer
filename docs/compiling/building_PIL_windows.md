# Building PIL

## Setup Dependencies

Check <https://github.com/python-pillow/Pillow/blob/main/winbuild/build.rst>
for what needs to be installed via Visual Studio Installer

You cannot have msys2 installed in the default location or it will break CMake... There is no good solution I could fine besides renaming the msys2 folder temporarily.

TODO: Check if `SET CMAKE_CONFIGURE_ARGS = -DCMAKE_IGNORE_PREFEX_PATH=C:/msys64` works

```text
python winbuild\build_prepare.py --no-fribidi --no-imagequant
```

## Optimization Flags

To get better performance than provided builds, you can use a newer instruction set then default.
I tried using AVX instructions but those broke the build step.

```text
SET CL=/O2 /favor:INTEL64 /arch:SSE4.2
```

## Compilation

```text
winbuild\build\build_dep_all.cmd
winbuild\build\build_env.cmd
pip install --no-cache-dir -v -C raqm=disabled -C fribidi=disabled .
```
