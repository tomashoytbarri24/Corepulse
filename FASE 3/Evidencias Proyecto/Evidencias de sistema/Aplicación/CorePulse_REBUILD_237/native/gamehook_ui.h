#pragma once
#include "brand_marks.h"

// Match the Windows GDI host's Segoe UI family and font weights.  Text is
// rasterized at 48 px, then drawn at the monitor-dependent display size;
// loading only the 16 px regular face was visibly blurry at 1440p.
// No font files are shipped or copied: Windows provides them in Fonts.
static ImFont *g_cpFontRegular = nullptr;
static ImFont *g_cpFontSemibold = nullptr;
static ImFont *g_cpFontBold = nullptr;
static float g_cpTextScale = 1.0f;

static int g_cpMarkRects[CP_MARK_COUNT];

enum CorePulseFontWeight { CP_FONT_REGULAR, CP_FONT_SEMIBOLD, CP_FONT_BOLD };

static void panel_init_fonts() {
    ImGuiIO &io = ImGui::GetIO();
    char windowsDir[MAX_PATH] = {};
    const UINT length = GetWindowsDirectoryA(windowsDir, MAX_PATH);
    // The atlas always has a valid fallback, including on custom Windows
    // installations with missing fonts.
    ImFont *fallback = io.Fonts->AddFontDefault();
    g_cpFontRegular = fallback;
    g_cpFontSemibold = fallback;
    g_cpFontBold = fallback;
    if (length > 0 && length < MAX_PATH - 30) {
        char path[MAX_PATH] = {};
        snprintf(path, sizeof(path), "%s\\Fonts\\segoeui.ttf", windowsDir);
        if (GetFileAttributesA(path) != INVALID_FILE_ATTRIBUTES) {
            if (ImFont *face = io.Fonts->AddFontFromFileTTF(path, 48.0f))
                g_cpFontRegular = face;
        }
        snprintf(path, sizeof(path), "%s\\Fonts\\seguisb.ttf", windowsDir);
        if (GetFileAttributesA(path) != INVALID_FILE_ATTRIBUTES) {
            if (ImFont *face = io.Fonts->AddFontFromFileTTF(path, 48.0f))
                g_cpFontSemibold = face;
        }
        snprintf(path, sizeof(path), "%s\\Fonts\\segoeuib.ttf", windowsDir);
        if (GetFileAttributesA(path) != INVALID_FILE_ATTRIBUTES) {
            if (ImFont *face = io.Fonts->AddFontFromFileTTF(path, 48.0f))
                g_cpFontBold = face;
        }
    }
    if (g_cpFontSemibold == fallback) g_cpFontSemibold = g_cpFontRegular;
    if (g_cpFontBold == fallback) g_cpFontBold = g_cpFontSemibold;
    io.FontDefault = g_cpFontRegular;
    // GDI's negative font height measures the em square; stb measures the full
    // ascent/descent. Match the actual Windows line metrics instead of drawing
    // the same nominal size visibly smaller inside games.
    HDC fontDC=CreateCompatibleDC(NULL);
    HFONT metricFont=CreateFontW(-48,0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,
        DEFAULT_CHARSET,OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,DEFAULT_QUALITY,DEFAULT_PITCH,L"Segoe UI");
    if(fontDC && metricFont) {
        HGDIOBJ old=SelectObject(fontDC,metricFont);TEXTMETRICW metrics={};
        if(GetTextMetricsW(fontDC,&metrics) && metrics.tmHeight>=48 && metrics.tmHeight<=80)
            g_cpTextScale=metrics.tmHeight/48.0f;
        SelectObject(fontDC,old);
    }
    if(metricFont)DeleteObject(metricFont);if(fontDC)DeleteDC(fontDC);
    for(int i=0;i<CP_MARK_COUNT;++i)
        g_cpMarkRects[i]=io.Fonts->AddCustomRectRegular(0x110000+i,CP_MARKS[i].width+2,CP_MARKS[i].height+2);
    io.Fonts->Build();
    unsigned char *pixels=nullptr;int width=0,height=0;
    io.Fonts->GetTexDataAsAlpha8(&pixels,&width,&height);
    for(int i=0;i<CP_MARK_COUNT && pixels;++i) {
        const ImFontAtlasCustomRect *r=io.Fonts->GetCustomRectByIndex(g_cpMarkRects[i]);
        const CorePulseBrandMask &mark=CP_MARKS[i];
        if(!r || !r->IsPacked())continue;
        for(int y=0;y<r->Height;++y)memset(pixels+(r->Y+y)*width+r->X,0,r->Width);
        for(int j=0;j<mark.count;++j) {
            const CorePulseBrandRun &run=mark.runs[j];
            memset(pixels+(r->Y+1+run.y)*width+r->X+1+run.x,run.alpha,run.width);
        }
    }
}

static ImFont *panel_font(CorePulseFontWeight weight = CP_FONT_REGULAR) {
    ImFont *font = weight == CP_FONT_BOLD ? g_cpFontBold :
                   weight == CP_FONT_SEMIBOLD ? g_cpFontSemibold : g_cpFontRegular;
    return font ? font : ImGui::GetFont();
}

// Activate the software cursor and release game clipping before ImGui reads
// input on the very first panel frame.
static void prepare_panel_mouse(const CorePulseOverlayState &st) {
    const bool panel = (st.flags & COREPULSE_OVERLAY_PANEL) != 0;
    if (panel && !g_panelPreviously) {
        GetClipCursor(&g_previousClip);
        POINT point = {};
        GetCursorPos(&point);
        ScreenToClient(g_gameWindow, &point);
        InterlockedExchange(&g_virtualMouseX, point.x);
        InterlockedExchange(&g_virtualMouseY, point.y);
        InterlockedExchange(&g_rawMouseSeen, 0);
        InterlockedExchange(&g_rawLeftDown, 0);
        InterlockedExchange(&g_rawRightDown, 0);
        InterlockedExchange(&g_rawWheel, 0);
        InterlockedExchange(&g_mouseMessageTick, 0);
    }
    if (panel) ClipCursor(nullptr);
    if (!panel && g_panelPreviously) ClipCursor(&g_previousClip);
    g_panelPreviously = panel;
    ImGui::GetIO().MouseDrawCursor = panel;
}

// Shared presentation for every in-game graphics backend. Kept in one place so
// D3D9/10/11/12 and OpenGL have the same layout and mouse targets.
static float g_cpOsdAlpha = 1.0f;
static ImU32 panel_color(unsigned int rgb, int alpha = 255) {
    alpha = (int)(alpha*g_cpOsdAlpha);
    return IM_COL32((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255, alpha);
}

static unsigned int panel_mix(unsigned int a, unsigned int b, int percent) {
    unsigned int r = (((a >> 16)&255)*(100-percent) + ((b >> 16)&255)*percent)/100;
    unsigned int g = (((a >> 8)&255)*(100-percent) + ((b >> 8)&255)*percent)/100;
    unsigned int blue = ((a&255)*(100-percent) + (b&255)*percent)/100;
    return (r << 16) | (g << 8) | blue;
}

static void panel_text(ImDrawList *draw, ImVec2 origin, float x, float y, float scale,
                       float size, ImU32 color, const char *value,
                       float clipLeft = -1.0f, float clipRight = -1.0f,
                       CorePulseFontWeight weight = CP_FONT_REGULAR) {
    if (!value) return;
    size *= g_cpTextScale;
    ImVec2 at(origin.x + x*scale, origin.y + y*scale);
    if (clipRight > clipLeft) {
        ImVec4 clip(origin.x + clipLeft*scale, at.y,
                    origin.x + clipRight*scale, at.y + size*scale + 3.0f);
        draw->AddText(panel_font(weight), size*scale, at, color, value, nullptr, 0.0f, &clip);
    } else {
        draw->AddText(panel_font(weight), size*scale, at, color, value);
    }
}

static void panel_text_right(ImDrawList *draw, ImVec2 origin, float right, float y,
                             float scale, float size, ImU32 color, const char *value,
                             CorePulseFontWeight weight = CP_FONT_BOLD) {
    if (!value) return;
    const float width = panel_font(weight)->CalcTextSizeA(size*scale*g_cpTextScale, FLT_MAX, 0.0f, value).x;
    panel_text(draw, origin, right-width/scale, y, scale, size, color, value,
               -1.0f, -1.0f, weight);
}

// Logos share the same antialiased mask as GDI, uploaded once with the font atlas.
static void panel_mark(ImDrawList *draw,ImVec2 at,float scale,int index) {
    ImFontAtlas *atlas=ImGui::GetIO().Fonts;
    const ImFontAtlasCustomRect *r=atlas->GetCustomRectByIndex(g_cpMarkRects[index]);
    if(!r || !r->IsPacked() || !atlas->TexID)return;
    const CorePulseBrandMask &mark=CP_MARKS[index];
    float width=index<=CP_MARK_INTEL?32:28,height=width*mark.height/mark.width;
    ImVec2 a(at.x-width*scale/2,at.y-height*scale/2),b(a.x+width*scale,a.y+height*scale);
    ImVec2 uv0((r->X+1.0f)/atlas->TexWidth,(r->Y+1.0f)/atlas->TexHeight);
    ImVec2 uv1((r->X+1.0f+mark.width)/atlas->TexWidth,(r->Y+1.0f+mark.height)/atlas->TexHeight);
    draw->AddImage(atlas->TexID,a,b,uv0,uv1,IM_COL32_WHITE);
}

static void panel_elided(ImDrawList *draw,ImVec2 origin,float scale,float x,float y,float width,const char *text) {
    char value[256];snprintf(value,sizeof(value),"%s",text?text:"N/A");
    const float size=12*scale*g_cpTextScale;
    if(panel_font()->CalcTextSizeA(size,FLT_MAX,0,value).x>width*scale) {
        size_t count=strlen(value);
        while(count && panel_font()->CalcTextSizeA(size,FLT_MAX,0,value).x+panel_font()->CalcTextSizeA(size,FLT_MAX,0,"...").x>width*scale) {
            --count;while(count && (value[count]&0xC0)==0x80)--count;value[count]=0;
        }
        if(count+3<sizeof(value))strcat(value,"...");
    }
    panel_text(draw,origin,x,y,scale,12,IM_COL32(236,244,252,255),value,x,x+width);
}

static void panel_card(ImDrawList *draw,ImVec2 origin,float scale,CorePulsePanelRect r,
                       const char *label,const char *value,const char *name,const char *detail,
                       const char *brand,unsigned int accent,unsigned int base) {
    auto at=[origin,scale](float x,float y){return ImVec2(origin.x+x*scale,origin.y+y*scale);};
    draw->AddRectFilled(at(r.x,r.y),at(r.x+r.w,r.y+r.h),panel_color(panel_mix(base,accent,7),250),8*scale);
    draw->AddRect(at(r.x,r.y),at(r.x+r.w,r.y+r.h),panel_color(panel_mix(base,0xC8DAEE,16),245),8*scale);
    draw->AddRectFilled(at(r.x+12,r.y+19),at(r.x+48,r.y+55),panel_color(panel_mix(base,accent,24)),5*scale);
    panel_mark(draw,at(r.x+30,r.y+37),scale,cp_mark_index(brand,label));
    panel_text(draw,origin,r.x+60,r.y+13,scale,12,panel_color(accent),label,-1,-1,CP_FONT_SEMIBOLD);
    panel_text_right(draw,origin,r.x+r.w-13,r.y+4,scale,22,panel_color(accent),value,CP_FONT_BOLD);
    panel_elided(draw,origin,scale,r.x+60,r.y+38,r.w-73,name);
    panel_text(draw,origin,r.x+14,r.y+71,scale,12,IM_COL32(170,188,207,255),detail,r.x+14,r.x+r.w-14);
}

// REBUILD 197: círculo con rayo, mismo dibujo que la ventana externa.
static void panel_quick_button(ImDrawList *draw, ImVec2 origin, float sc, unsigned int base, unsigned int cyan,
                               float cx = 357, float cy = 20) {
    const ImVec2 c(origin.x + cx*sc, origin.y + cy*sc);
    const float r = 11*sc;
    draw->AddCircleFilled(c, r, panel_color(panel_mix(base, cyan, 22)), 28);
    draw->AddCircle(c, r, panel_color(cyan, 150), 28, 1.2f*sc);
    auto at = [&](float x, float y) { return ImVec2(c.x + x*sc, c.y + y*sc); };
    draw->AddTriangleFilled(at(2.6f,-7.5f), at(-4.2f,1.2f), at(1.0f,1.2f), panel_color(cyan));
    draw->AddTriangleFilled(at(-1.0f,-1.2f), at(4.2f,-1.2f), at(-2.6f,7.5f), panel_color(cyan));
    InterlockedExchange(&g_cpQuickBtn[0], (LONG)(c.x - r - 3*sc));
    InterlockedExchange(&g_cpQuickBtn[1], (LONG)(c.y - r - 3*sc));
    InterlockedExchange(&g_cpQuickBtn[2], (LONG)(c.x + r + 3*sc));
    InterlockedExchange(&g_cpQuickBtn[3], (LONG)(c.y + r + 3*sc));
}

static void draw_overlay(const CorePulseOverlayState &st) {
    ImGuiIO &io = ImGui::GetIO();
    InterlockedExchange(&g_cpQuickBtn[2], 0);
    InterlockedExchange(&g_cpQuickBtn[0], 0);
    const bool panel = (st.flags & COREPULSE_OVERLAY_PANEL) != 0;

    g_cpOsdAlpha = 1.0f;
    const unsigned int base = st.themeBase ? st.themeBase : 0x0F1828;
    const unsigned int depth = st.themeDepth ? st.themeDepth : 0x1B1025;
    const unsigned int accent = st.themeAccent ? st.themeAccent : 0x28B6EA;
    const unsigned int cyan = 0x27B6F0;
    const unsigned int teal = 0x37CBB8;
    const unsigned int muted = 0xAABCCF;
    const ImU32 white = IM_COL32(241,248,255,255);
    const ImGuiWindowFlags baseFlags = ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove |
        ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoResize |
        ImGuiWindowFlags_NoScrollbar | ImGuiWindowFlags_NoFocusOnAppearing;
    const int count = st.planCount < 0 ? 0 : st.planCount > 4 ? 4 : st.planCount;
    // REBUILD 214: panel de 1000 unidades; mismo tamaño en pantalla que el anterior.
    float panelScale = io.DisplaySize.x * 0.57f / (float)CP_PANEL_WIDTH;
    if (panelScale < 0.8f) panelScale = 0.8f;
    if (panelScale > 2.2f) panelScale = 2.2f;
    if ((io.DisplaySize.x-24.0f)/(float)CP_PANEL_WIDTH < panelScale)
        panelScale = (io.DisplaySize.x-24.0f)/(float)CP_PANEL_WIDTH;
    const float safePanelWidth = (float)CP_PANEL_WIDTH * panelScale;
    const float panelHeight = CP_PANEL_HEIGHT * panelScale;

    if (panel) {
        ImGui::SetNextWindowPos(ImVec2((io.DisplaySize.x - safePanelWidth) * 0.5f, 16.0f*panelScale), ImGuiCond_Always);
        ImGui::SetNextWindowSize(ImVec2(safePanelWidth, panelHeight), ImGuiCond_Always);
        ImGui::SetNextWindowBgAlpha(0.0f);
        ImGui::PushStyleColor(ImGuiCol_WindowBg, IM_COL32(0,0,0,0));
        ImGui::PushStyleColor(ImGuiCol_Border, rgb_color(panel_mix(base, accent, 48)));
        ImGui::PushStyleVar(ImGuiStyleVar_WindowRounding, 24.0f*panelScale);
        ImGui::PushStyleVar(ImGuiStyleVar_WindowBorderSize, 0.0f);
        ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0,0));
        ImGui::Begin("CorePulse##panel", nullptr, baseFlags);
        ImVec2 panelOrigin = ImGui::GetWindowPos();
        ImDrawList *draw = ImGui::GetWindowDrawList();
        const float s=panelScale;
        auto at=[&](float x,float y){return ImVec2(panelOrigin.x+x*s,panelOrigin.y+y*s);};
        const unsigned int danger=0xF36B75, warn=0xE9B768;
        // Fondo con los colores del tema de CorePulse.
        draw->AddRectFilled(at(0,0),at(CP_PANEL_WIDTH,CP_PANEL_HEIGHT),panel_color(panel_mix(base,depth,35),246),18*s);
        draw->AddRect(at(0,0),at(CP_PANEL_WIDTH,CP_PANEL_HEIGHT),panel_color(panel_mix(base,accent,45),220),18*s,ImDrawCornerFlags_All,1.2f*s);
        panel_card(draw,panelOrigin,s,cp_panel_card(0),"CPU",st.cpu,st.cpuName,st.cpuTemp,st.cpuBrand,st.cpuRgb,base);
        panel_card(draw,panelOrigin,s,cp_panel_card(1),"GPU",st.gpu,st.gpuName,st.gpuTemp,st.gpuBrand,st.gpuRgb,base);
        panel_card(draw,panelOrigin,s,cp_panel_card(2),"RAM",st.ram,st.ramInfo,"","",teal,base);
        panel_card(draw,panelOrigin,s,cp_panel_card(3),"DISCO",st.diskPercent,st.diskName,st.diskInfo,"",0xA66BD6,base);
        auto button=[&](CorePulsePanelRect r,const char *id,int code,unsigned int tone,bool on,const char *label,const char *extra){
            draw->AddRectFilled(at(r.x,r.y),at(r.x+r.w,r.y+r.h),panel_color(panel_mix(base,tone,on?30:12)),7*s);
            draw->AddRect(at(r.x,r.y),at(r.x+r.w,r.y+r.h),panel_color(tone,on?230:90),7*s);
            panel_text(draw,panelOrigin,r.x+10,r.y+(r.h-14)/2,s,12,on?white:panel_color(panel_mix(0xFFFFFF,tone,25)),label,r.x+8,r.x+r.w-8,CP_FONT_SEMIBOLD);
            if(extra&&extra[0])panel_text_right(draw,panelOrigin,r.x+r.w-10,r.y+(r.h-13)/2,s,11,panel_color(teal),extra);
            ImGui::SetCursorPos(ImVec2(r.x*s,r.y*s));
            if(ImGui::InvisibleButton(id,ImVec2(r.w*s,r.h*s)))send_action(code);
            if(ImGui::IsItemHovered())draw->AddRect(at(r.x,r.y),at(r.x+r.w,r.y+r.h),panel_color(tone),7*s,ImDrawCornerFlags_All,1.6f*s);
        };
        // Programas pesados.
        panel_text(draw,panelOrigin,14,228,s,11,panel_color(muted),"Programas pesados en segundo plano");
        const int heavy=st.heavyCount<0?0:st.heavyCount>3?3:st.heavyCount;
        if(!heavy)panel_text(draw,panelOrigin,14,256,s,12,panel_color(muted),"No hay programas pesados abiertos.");
        for(int i=0;i<heavy;++i){
            CorePulsePanelRect r=cp_panel_heavy(i);
            draw->AddRectFilled(at(r.x,r.y),at(r.x+r.w,r.y+r.h),panel_color(panel_mix(base,muted,7)),7*s);
            panel_text(draw,panelOrigin,r.x+12,r.y+7,s,12,white,st.heavy[i].name,r.x+10,r.x+250);
            panel_text(draw,panelOrigin,r.x+260,r.y+8,s,11,panel_color(muted),st.heavy[i].info,r.x+258,r.x+470);
            char id[32];snprintf(id,sizeof(id),"kill%d##quick",i);
            button(cp_panel_heavy_close(i),id,200+i,danger,false,"Cerrar","");
        }
        // Cabecera y estado.
        panel_text(draw,panelOrigin,590,6,s,13,white,"Optimizar durante la partida",-1,-1,CP_FONT_SEMIBOLD);
        const char *labels3[3]={"RAM libre","CPU","Descargas"};
        const char *values3[3]={st.ramFree,st.cpuTempNow,st.netDown};
        const unsigned int tones3[3]={teal,st.cpuHot==2?danger:st.cpuHot==1?warn:accent,accent};
        for(int i=0;i<3;++i){
            CorePulsePanelRect r=cp_panel_status(i);
            const bool alert=i==1&&st.cpuHot;
            draw->AddRectFilled(at(r.x,r.y),at(r.x+r.w,r.y+r.h),panel_color(panel_mix(base,tones3[i],alert?26:10)),8*s);
            panel_text(draw,panelOrigin,r.x+10,r.y+7,s,11,panel_color(alert?tones3[i]:muted),labels3[i]);
            panel_text(draw,panelOrigin,r.x+10,r.y+24,s,16,alert?panel_color(tones3[i]):white,values3[i],r.x+8,r.x+r.w-8,CP_FONT_BOLD);
        }
        if(st.cpuHot){
            CorePulsePanelRect r=cp_panel_warning();
            const unsigned int tone=st.cpuHot==2?danger:warn;
            draw->AddRectFilled(at(r.x,r.y),at(r.x+r.w,r.y+r.h),panel_color(panel_mix(base,tone,20)),7*s);
            panel_text(draw,panelOrigin,r.x+10,r.y+7,s,11,panel_color(tone),"CPU cerca de su límite: puede bajar los FPS",r.x+8,r.x+270);
            button(cp_panel_warning_button(),"BALANCED##quick",7,tone,false,"Plan equilibrado","");
        } else if(st.quickNote[0]) {
            // Resultado de la última acción (por ejemplo, cuánta RAM se liberó).
            panel_text(draw,panelOrigin,592,101,s,11,panel_color(muted),st.quickNote,590,986);
        }
        // Acciones rápidas.
        panel_text(draw,panelOrigin,590,130,s,11,panel_color(muted),"Acciones rápidas");
        button(cp_panel_action(0),"RAM##quick",2,st.ramState==3?danger:teal,st.ramState==1||st.ramState==2,
               st.ramState==1?"Liberando RAM...":st.ramState==2?"RAM liberada":st.ramState==3?"Requiere permisos":"Liberar RAM",
               st.ramState==2?st.ramFreed:"");
        button(cp_panel_action(1),"UPD##quick",5,accent,st.updatesPaused!=0,
               st.updatesPaused?"Actualizaciones en pausa":st.canPauseUpdates?"Pausar actualizaciones":"Pausar act. (permisos)","");
        button(cp_panel_action(2),"PRI##quick",6,accent,st.priorityHigh!=0,st.priorityHigh?"Prioridad alta activa":"Prioridad alta al juego","");
        button(cp_panel_action(3),"OPEN##quick",3,accent,false,"Abrir CorePulse","");
        // Energía.
        panel_text(draw,panelOrigin,590,218,s,11,panel_color(muted),"Energía · Windows");
        for(int i=0;i<count&&i<3;++i){
            char id[32];snprintf(id,sizeof(id),"plan%d##quick",i);
            button(cp_panel_plan(i),id,100+i,accent,st.plans[i].active!=0,st.plans[i].name,"");
        }
        if(!count)panel_text(draw,panelOrigin,592,242,s,11,panel_color(muted),"Cargando planes...");
        CorePulsePanelRect close=cp_panel_close();
        panel_text(draw,panelOrigin,close.x+9,close.y+4,s,14,panel_color(muted),"×");
        ImGui::SetCursorPos(ImVec2(close.x*s,close.y*s));
        if(ImGui::InvisibleButton("CLOSE##quick",ImVec2(close.w*s,close.h*s)))send_action(1);
        ImGui::End();
        ImGui::PopStyleVar(3);
        ImGui::PopStyleColor(2);
        // The quick panel replaces the compact OSD until Shift+F2 closes it,
        // matching the external host and avoiding two surfaces on screen.
        return;
    }

    const bool compact = (st.flags & COREPULSE_OVERLAY_COMPACT) != 0;
    const CorePulseDesign d = cp_safe_design(st.design);
    const float sc = cp_osd_scale(io.DisplaySize.x,io.DisplaySize.y,d,compact);
    if (st.flags & COREPULSE_OVERLAY_MINIMAL) {
        // REBUILD 200: línea minimalista.
        CorePulseMinSeg segs[8]; int lineWidth=0;
        const int n=cp_min_layout(d,(st.flags&COREPULSE_OVERLAY_TEMPS)!=0,(st.flags&COREPULSE_OVERLAY_QUICKBTN)!=0,segs,&lineWidth);
        const float w=lineWidth*sc, h=CP_MIN_HEIGHT*sc;
        const float mx=cp_osd_position(io.DisplaySize.x,w,sc,d.x), my=cp_osd_position(io.DisplaySize.y,h,sc,d.y);
        g_cpOsdAlpha=d.opacity/100.0f;
        ImGui::SetNextWindowPos(ImVec2(mx,my),ImGuiCond_Always);
        ImGui::SetNextWindowSize(ImVec2(w,h),ImGuiCond_Always);
        ImGui::SetNextWindowBgAlpha(g_cpOsdAlpha);
        ImGui::PushStyleColor(ImGuiCol_WindowBg,rgb_color(panel_mix(base,depth,30)));
        ImGui::PushStyleColor(ImGuiCol_Border,IM_COL32(0,0,0,0));
        ImGui::PushStyleVar(ImGuiStyleVar_WindowRounding,h*0.5f);
        ImGui::PushStyleVar(ImGuiStyleVar_WindowBorderSize,0.0f);
        ImGui::Begin("CorePulse##line",nullptr,baseFlags|ImGuiWindowFlags_NoInputs);
        const ImVec2 o=ImGui::GetWindowPos();
        ImDrawList *dl=ImGui::GetWindowDrawList();
        const ImU32 value=panel_color(0xF1F8FF), label=panel_color(muted), dot=panel_color(0x5A6B82);
        char text[48], extra[24];
        for(int i=0;i<n;++i){
            const CorePulseMinSeg s=segs[i];
            if(i>0 && s.kind!=6) panel_text(dl,o,s.x-11,9,sc,12,dot,"•");
            if(s.kind==6){panel_quick_button(dl,o,sc,base,cyan,s.x+11,17);continue;}
            const char *names[6]={"FPS","FT","CPU","GPU","RAM","DISCO"};
            panel_text(dl,o,s.x,11,sc,9,label,names[s.kind],-1,-1,CP_FONT_SEMIBOLD);
            const float vx=s.x+(s.kind==1?18:s.kind==5?36:s.kind==0?26:28);
            if(s.kind==0){cp_fps_text(st.fps,text,sizeof(text));panel_text(dl,o,vx,6,sc,15,panel_color(cp_fps_rgb(st.fps)),text,-1,-1,CP_FONT_BOLD);}
            else if(s.kind==1){cp_ft_text(st.frameMs,st.frameCount>120?120:st.frameCount,st.fps,text,sizeof(text));panel_text(dl,o,vx,8,sc,12,value,text,-1,-1,CP_FONT_SEMIBOLD);}
            else if(s.kind==2||s.kind==3){
                panel_text(dl,o,vx,8,sc,12,value,s.kind==2?st.cpu:st.gpu,-1,-1,CP_FONT_SEMIBOLD);
                if(st.flags&COREPULSE_OVERLAY_TEMPS){cp_temp_text(s.kind==2?st.cpuTemp:st.gpuTemp,extra,sizeof(extra));panel_text(dl,o,vx+36,10,sc,10,label,extra);}
            } else if(s.kind==4){
                cp_ram_text(st.ramInfo,text,sizeof(text));panel_text(dl,o,vx,8,sc,12,value,text,-1,-1,CP_FONT_SEMIBOLD);
                const float pct=cp_has_number(st.ram)?cp_number(st.ram):0.0f;
                const ImVec2 a(o.x+(vx+46)*sc,o.y+15*sc), b(o.x+(vx+78)*sc,o.y+20*sc);
                dl->AddRectFilled(a,b,panel_color(0x26334A),3*sc);
                dl->AddRectFilled(a,ImVec2(a.x+(b.x-a.x)*(pct<0?0:pct>100?1:pct/100.0f),b.y),panel_color(0x36D6A0),3*sc);
            } else panel_text(dl,o,vx,8,sc,12,value,st.diskPercent,-1,-1,CP_FONT_SEMIBOLD);
        }
        ImGui::End();
        ImGui::PopStyleVar(2); ImGui::PopStyleColor(2);
        g_cpOsdAlpha=1.0f;
        return;
    }
    const float osdWidth=382*sc, osdHeight=cp_osd_height(compact,d.frametime)*sc;
    const float x=cp_osd_position(io.DisplaySize.x,osdWidth,sc,d.x);
    const float y=cp_osd_position(io.DisplaySize.y,osdHeight,sc,d.y);
    g_cpOsdAlpha=d.opacity/100.0f;
    ImGui::SetNextWindowPos(ImVec2(x,y),ImGuiCond_Always);
    ImGui::SetNextWindowSize(ImVec2(osdWidth,osdHeight),ImGuiCond_Always);
    ImGui::SetNextWindowBgAlpha(g_cpOsdAlpha);
    ImGui::PushStyleColor(ImGuiCol_WindowBg,rgb_color(panel_mix(base,depth,24)));
    ImGui::PushStyleColor(ImGuiCol_Border,IM_COL32(0,0,0,0));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowRounding,18*sc);
    ImGui::PushStyleVar(ImGuiStyleVar_WindowBorderSize,0.0f);
    ImGui::Begin("CorePulse##osd",nullptr,baseFlags|ImGuiWindowFlags_NoInputs);
    const ImVec2 origin=ImGui::GetWindowPos();
    ImDrawList *draw=ImGui::GetWindowDrawList();
    const ImU32 text=panel_color(0xF1F8FF);
    panel_text(draw,origin,14,9,sc,17,text,"Core",-1,-1,CP_FONT_BOLD);
    panel_text(draw,origin,53,9,sc,17,panel_color(cyan),"Pulse",-1,-1,CP_FONT_BOLD);
    if(st.flags & COREPULSE_OVERLAY_QUICKBTN) panel_quick_button(draw,origin,sc,base,cyan);
    const char *labels[5]={"FPS","CPU","GPU","RAM","DISCO"};
    const char *values[5]={st.fps,st.cpu,st.gpu,st.ram,st.diskPercent};
    const char *detail[5]={"",st.cpuTemp,st.gpuTemp,"",""};
    const unsigned int colors[5]={cyan,st.cpuRgb,st.gpuRgb,teal,0xA66BD6};
    const float tileW=(354-(d.metricCount-1)*d.gap)/(float)d.metricCount;
    const float tileH=compact?52:70;
    for(int i=0;i<d.metricCount;++i){
        const int key=d.metricOrder[i]; const float bx=14+i*(tileW+d.gap);
        const ImVec2 a(origin.x+bx*sc,origin.y+40*sc);
        const ImVec2 b(origin.x+(bx+tileW)*sc,origin.y+(40+tileH)*sc);
        draw->AddRectFilled(a,b,panel_color(panel_mix(base,colors[key],12)),10*sc);
        panel_text(draw,origin,bx+8,47,sc,10,panel_color(colors[key]),labels[key]);
        panel_text(draw,origin,bx+8,62,sc,key==0?22:16,text,values[key],bx+8,bx+tileW-5,CP_FONT_BOLD);
        if(!compact && (st.flags&COREPULSE_OVERLAY_TEMPS))
            panel_text(draw,origin,bx+8,90,sc,10,panel_color(muted),detail[key],bx+8,bx+tileW-4);
    }
    if(d.frametime){
        const float top=40+tileH+12;
        float maximum=50;
        const int n=cp_clamp(st.frameCount,0,120);
        for(int i=0;i<n;++i) if(st.frameMs[i]>maximum) maximum=st.frameMs[i];
        char last[48];
        if(n)snprintf(last,sizeof(last),"Frametime  %.1f ms",st.frameMs[n-1]);
        else snprintf(last,sizeof(last),"Frametime  N/A");
        panel_text(draw,origin,14,top,sc,10,panel_color(muted),last);
        const float graphTop=top+19, graphH=44;
        for(int i=1;i<=2;++i){
            float gy=graphTop+graphH-(16.667f*i/maximum)*graphH;
            draw->AddLine(ImVec2(origin.x+14*sc,origin.y+gy*sc),ImVec2(origin.x+368*sc,origin.y+gy*sc),
                          panel_color(panel_mix(base,muted,22)),sc);
        }
        for(int i=1;i<n;++i){
            draw->AddLine(ImVec2(origin.x+(14+(i-1)*354.0f/(n-1))*sc,
                                origin.y+(graphTop+graphH-st.frameMs[i-1]/maximum*graphH)*sc),
                          ImVec2(origin.x+(14+i*354.0f/(n-1))*sc,
                                origin.y+(graphTop+graphH-st.frameMs[i]/maximum*graphH)*sc),
                          panel_color(cyan),1.5f*sc);
        }
        if(n<2)panel_text(draw,origin,14,graphTop+12,sc,10,panel_color(muted),"Sin fotogramas ETW recientes");
    }
    ImGui::End();
    ImGui::PopStyleVar(2); ImGui::PopStyleColor(2);
    g_cpOsdAlpha=1.0f;
}
