@echo off
setlocal
cd /d "%~dp0"
set "VSDEVCMD=C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat"
set "ONEAPI=C:\Program Files (x86)\Intel\oneAPI\setvars.bat"
set "TOOLS=%APPDATA%\Python\Python314\Scripts"
if not exist "%VSDEVCMD%" (echo Visual Studio 2026 C++ tools are missing & exit /b 1)
if not exist "%ONEAPI%" (echo Intel oneAPI is missing & exit /b 1)
call "%VSDEVCMD%" -arch=x64 || exit /b 1
call "%ONEAPI%" || exit /b 1
"%TOOLS%\cmake.exe" -S engine/sycl -B build-win-arl -G Ninja -DCMAKE_MAKE_PROGRAM="%TOOLS%\ninja.exe" -DCMAKE_C_COMPILER=icx -DCMAKE_CXX_COMPILER=icx -DCMAKE_BUILD_TYPE=Release -DSTRATA_GEOMETRY=q4_lite -DSTRATA_BUILD_TESTS=OFF -DSTRATA_SYCL_XMX_SG16=OFF -DSTRATA_SYCL_I8_ESIMD=OFF || exit /b 1
"%TOOLS%\cmake.exe" --build build-win-arl --target strata --parallel 16
exit /b %ERRORLEVEL%
