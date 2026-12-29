# L4D2 Autoexec Visual Config

Configurador visual de escritorio en Python (Tkinter) para generar, previsualizar y administrar `autoexec.cfg` en **Left 4 Dead 2** sin editar comandos manualmente.

## Características
- **Detección automática** de la carpeta `left4dead2\cfg` desde Steam (`steam_finder.py`), con opción de selección manual.
- **Colores de Glows / Contornos**: personaliza los colores de supervivientes (sano, herido, con bilis), ítems cercanos/lejanos, infectados aliados/fantasma y superviviente atrapado/Tank.
- **Presets de Red / Rates**: perfiles listos para *Oficial Valve (30 tick)*, *Competitivo / 60 tick* y *Competitivo / 100 tick* (`cl_cmdrate`, `cl_updaterate`, `cl_interp`, `cl_interp_ratio`, `rate`).
- **Cámara, HUD y Mira nativa**: ajusta `cl_viewmodelfovsurvivor`, `mat_monitorgamma`, `net_graph` y color/opacidad/grosor/dinamismo de la mira (`cl_crosshair_*`).
- **Binds rápidos**: editor de teclas y comandos (`F1`, `F2`, `F3`, `F10` y personalizados).
- **Respaldo automático e importación/exportación**: crea `autoexec.cfg.bak` antes de sobrescribir el archivo existente y permite guardar/cargar perfiles en JSON.

## Descarga
Puedes descargar el ejecutable compilado para Windows desde el tag `v1.0.0`:
- **Descarga directa:** [L4D2_Autoexec_Config.exe (v1.0.0)](https://github.com/jvliet585/l4d2-autoexec-config/raw/v1.0.0/dist/L4D2_Autoexec_Config.exe)
- **Página del Release:** [v1.0.0](https://github.com/jvliet585/l4d2-autoexec-config/releases/tag/v1.0.0)

## Estructura del proyecto
- `main.py`: interfaz gráfica y lógica principal de la aplicación.
- `l4d2_commands.py`: catálogo de cvars, valores por defecto y presets de red.
- `cfg_generator.py`: generación del `autoexec.cfg`, respaldo automático y perfiles JSON.
- `steam_finder.py`: búsqueda automática de la carpeta `cfg` de Left 4 Dead 2.
- `build_exe.bat` / `L4D2_Autoexec_Config.spec`: configuración para compilar con PyInstaller.

## Compilar el `.exe`
```bat
build_exe.bat
```
El ejecutable se genera en `dist\L4D2_Autoexec_Config.exe`.
