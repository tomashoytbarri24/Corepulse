#pragma once
#include <windows.h>
#include <stdint.h>
#include "overlay_layout.h"

// Versioned, local-session IPC between the Python controller and the game renderer.
#define COREPULSE_OVERLAY_MAGIC 0x43504F35u
#define COREPULSE_OVERLAY_STATE "Local\\CorePulseOverlayStateV5"
#define COREPULSE_OVERLAY_ACTIONS "Local\\CorePulseOverlayActionsV5"
#define COREPULSE_OVERLAY_ENABLED 1u
#define COREPULSE_OVERLAY_PANEL 2u
#define COREPULSE_OVERLAY_TEMPS 4u
#define COREPULSE_OVERLAY_COMPACT 8u
#define COREPULSE_OVERLAY_DRAW 16u // fullscreen: render inside the game
#define COREPULSE_OVERLAY_QUICKBTN 32u // REBUILD 197: botón del panel rápido en el OSD
#define COREPULSE_OVERLAY_MINIMAL 64u // REBUILD 200: estilo de una sola línea

#pragma pack(push, 1)
struct CorePulsePlan {
    char guid[64];
    char name[64];
    int32_t active;
};
// REBUILD 214: programa pesado del panel rápido.
struct CorePulseHeavy {
    char name[48];
    char info[40];
};
struct CorePulseOverlayState {
    int32_t seqBegin;
    uint32_t magic;
    uint32_t targetPid;
    uint32_t flags;
    uint64_t tickMs;
    int32_t corner;
    char cpu[32];
    char gpu[32];
    char ram[32];
    char fps[32];
    char cpuTemp[32];
    char gpuTemp[32];
    uint32_t cpuRgb;
    uint32_t gpuRgb;
    char cpuName[96];
    char gpuName[96];
    char ramInfo[48];
    char diskName[96];
    char diskInfo[48];
    char diskPercent[16];
    char cpuBrand[16];
    char gpuBrand[16];
    uint32_t themeBase;
    uint32_t themeDepth;
    uint32_t themeAccent;
    int32_t planCount;
    CorePulsePlan plans[4];
    CorePulseDesign design;
    int32_t frameCount;
    float frameMs[120];
    char captureStatus[80];
    // REBUILD 214: panel rápido «Optimizar durante la partida».
    char ramFree[24];
    char cpuTempNow[24];
    int32_t cpuHot;          // 0 normal, 1 alta (>= 90 °C), 2 límite (>= 95 °C)
    char netDown[32];
    int32_t updatesPaused;
    int32_t priorityHigh;
    int32_t canPauseUpdates; // CorePulse con permisos completos
    char ramFreed[24];
    char quickNote[96];
    int32_t ramState;        // 0 listo, 1 liberando, 2 liberada, 3 sin permisos / error
    int32_t heavyCount;
    CorePulseHeavy heavy[3];
    int32_t seqEnd;
};
#pragma pack(pop)
#ifdef __cplusplus
static_assert(sizeof(CorePulseOverlayState) == 2308, "CorePulse overlay IPC layout changed");
#endif
struct CorePulseOverlayActions {
    volatile LONG code; // 1 cerrar, 2 RAM, 3 abrir CorePulse, 4 panel rápido, 5 actualizaciones, 6 prioridad, 7 plan equilibrado, 100-102 plan, 200-202 cerrar programa
    volatile LONG hookedPid;
    volatile LONG error;
    volatile LONG fpsMilli; // FPS * 1000, from the in-game Present hook
    volatile LONG frameTick; // GetTickCount64 low 32 bits
    volatile LONG fpsSource; // 1 = Present/SwapBuffers, 2 = D3D9 EndScene estimate
};

#if defined(__cplusplus) && defined(COREPULSE_GAME_HOOK)
// REBUILD 197: rectángulo del botón con rayo en coordenadas de cliente del
// juego. Solo responde si Windows muestra el cursor (menús, ventana, pausa);
// mientras se juega con el mouse capturado sigue sirviendo Shift+F2.
static volatile LONG g_cpQuickBtn[4] = {0, 0, 0, 0};
static volatile LONG g_cpQuickDown = 0;
static bool cp_quick_button_input(UINT msg, LPARAM lp, CorePulseOverlayActions *actions) {
    if (msg != WM_LBUTTONDOWN && msg != WM_LBUTTONUP && msg != WM_LBUTTONDBLCLK) return false;
    if (g_cpQuickBtn[2] <= g_cpQuickBtn[0]) return false;
    CURSORINFO cursor = {sizeof(cursor)};
    if (!GetCursorInfo(&cursor) || !(cursor.flags & CURSOR_SHOWING)) return false;
    const LONG x = (SHORT)LOWORD(lp), y = (SHORT)HIWORD(lp);
    if (x < g_cpQuickBtn[0] || x >= g_cpQuickBtn[2] || y < g_cpQuickBtn[1] || y >= g_cpQuickBtn[3]) return false;
    if (msg == WM_LBUTTONUP) {
        if (g_cpQuickDown && actions) InterlockedExchange(&actions->code, 4);
        InterlockedExchange(&g_cpQuickDown, 0);
    } else {
        InterlockedExchange(&g_cpQuickDown, 1);
    }
    return true;
}
#endif
