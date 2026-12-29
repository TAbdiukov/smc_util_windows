@echo off
setlocal
call "%VSINSTALLDIR%VC\Auxiliary\Build\vcvarsall.bat" %1 || exit /b 1
pushd "%~3" || exit /b 1
cl /nologo /TC /W4 /WX /O2 /MT /LD /D_CRT_SECURE_NO_WARNINGS "%~dp0mock_smc.c" "%~dp0mock_inpout.c" /Fe"%~2" || exit /b 1
cl /nologo /TC /W4 /WX /O2 /MT /D_CRT_SECURE_NO_WARNINGS "%~dp0mock_shutdown.c" /Fe:shutdown.exe || exit /b 1
popd
