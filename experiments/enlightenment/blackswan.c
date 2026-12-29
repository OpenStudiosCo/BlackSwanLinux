/*
 * Black Swan M3 experiment A: a minimal Enlightenment module that draws one
 * floating horizontal taskbar of compositor mirrors, one per application window.
 *
 * The taskbar lives directly on the compositor canvas. Each preview is the
 * Evas mirror returned by e_comp_object_util_mirror_add, so it shows the same
 * client image the compositor draws.
 *
 * When BLACKSWAN_M3_TEST is set the module also serves a file-based test
 * control channel. That channel only observes and triggers taskbar actions.
 */
#include <e.h>

#define BAR_HEIGHT 120
#define BAR_MARGIN 12
#define CELL_PAD 4
#define CELL_GAP 6
#define ICON_SIZE 20
#define LAYER E_LAYER_CLIENT_EDGE

typedef struct Item Item;

struct Item
{
   E_Client *ec;
   int id;
   Evas_Object *cell;
   Evas_Object *mirror;
   Evas_Object *icon;
   Evas_Object *fallback;
   Evas_Object *marker;
   unsigned long updates;
   Eina_Bool iconic_ref;
   Eina_Bool ec_gone;
};

static Evas_Object *bar;
static Eina_List *items;
static Eina_List *handlers;
static Ecore_Idle_Enterer *idler;
static E_Client_Hook *hook;
static Ecore_Timer *control_timer;
static E_Zone_Obstacle *obstacle;
static E_Menu *menu;
static int menu_target;
static int next_id = 1;
static Eina_Bool suspended;
static Eina_Bool dirty_layout = EINA_TRUE;
static Eina_Bool ready;
static char control_dir[PATH_MAX];
static FILE *events;
static Eina_Bool sampling;
static Evas_Object *snap;
static char snap_path[PATH_MAX];
static char snap_seq[32];
static Eina_Bool dismiss_dialogs;

static double
wall(void)
{
   struct timeval tv;
   gettimeofday(&tv, NULL);
   return tv.tv_sec + tv.tv_usec / 1e6;
}

static E_Zone *
zone_get(void)
{
   return e_zone_current_get();
}

static const char *
title_of(Item *it)
{
   const char *name = e_client_util_name_get(it->ec);
   return name ? name : "";
}

static const char *
app_id_of(Item *it)
{
   E_Client *ec = it->ec;
   if (ec->desktop && ec->desktop->orig_path) return ecore_file_file_get(ec->desktop->orig_path);
   if (ec->icccm.class) return ec->icccm.class;
   if (ec->icccm.name) return ec->icccm.name;
   return "";
}

static const char *
app_name_of(Item *it)
{
   E_Client *ec = it->ec;
   if (ec->desktop && ec->desktop->name) return ec->desktop->name;
   return app_id_of(it);
}

static Eina_Bool
wanted(E_Client *ec)
{
   if (e_client_util_ignored_get(ec) || e_client_util_is_popup(ec)) return EINA_FALSE;
   if (e_object_is_del(E_OBJECT(ec)) || ec->new_client || ec->internal || ec->internal_elm_win) return EINA_FALSE;
   if (eina_streq(ec->icccm.name, "E")) return EINA_FALSE;
   if (!ec->desk || !ec->zone) return EINA_FALSE;
   if (ec->user_skip_winlist || ec->netwm.state.skip_taskbar) return EINA_FALSE;
   if (ec->netwm.type != E_WINDOW_TYPE_NORMAL && ec->netwm.type != E_WINDOW_TYPE_DIALOG &&
       ec->netwm.type != E_WINDOW_TYPE_UNKNOWN) return EINA_FALSE;
   return EINA_TRUE;
}

static Item *
find_client(E_Client *ec)
{
   Eina_List *l;
   Item *it;
   EINA_LIST_FOREACH(items, l, it)
     if (it->ec == ec) return it;
   return NULL;
}

static Item *
find_id(int id)
{
   Eina_List *l;
   Item *it;
   EINA_LIST_FOREACH(items, l, it)
     if (it->id == id) return it;
   return NULL;
}

static E_Desk *
desk_index(int index)
{
   E_Zone *z = zone_get();
   int count = z->desk_x_count * z->desk_y_count;
   if (index >= count)
     {
        e_zone_desk_count_set(z, index + 1, 1);
        z = zone_get();
     }
   return e_desk_at_pos_get(z, index);
}

static int
desk_number(E_Desk *d)
{
   return d->y * d->zone->desk_x_count + d->x;
}

static void
activate(Item *it)
{
   E_Client *ec = it->ec;
   if (ec->desk && !ec->sticky && ec->desk != e_desk_current_get(ec->zone))
     e_desk_show(ec->desk);
   if (ec->iconic) e_client_uniconify(ec);
   e_client_activate(ec, EINA_TRUE);
   evas_object_raise(ec->frame);
   evas_object_focus_set(ec->frame, 1);
}

static void
toggle_minimized(Item *it)
{
   if (it->ec->iconic) activate(it);
   else e_client_iconify(it->ec);
}

static void
toggle_maximized(Item *it)
{
   if (it->ec->maximized) e_client_unmaximize(it->ec, e_config->maximize_policy);
   else e_client_maximize(it->ec, e_config->maximize_policy);
}

/* ---- context menu ---- */

static void
menu_cb_activate(void *d, E_Menu *m, E_Menu_Item *mi)
{
   Item *it = find_id(menu_target);
   if (it) activate(it);
}

static void
menu_cb_minimize(void *d, E_Menu *m, E_Menu_Item *mi)
{
   Item *it = find_id(menu_target);
   if (it) toggle_minimized(it);
}

static void
menu_cb_maximize(void *d, E_Menu *m, E_Menu_Item *mi)
{
   Item *it = find_id(menu_target);
   if (it) toggle_maximized(it);
}

static void
menu_cb_workspace(void *d, E_Menu *m, E_Menu_Item *mi)
{
   Item *it = find_id(menu_target);
   if (!it || !it->ec->desk) return;
   {
      E_Zone *z = it->ec->zone;
      int count = MAX(2, (int)(z->desk_x_count * z->desk_y_count));
      e_client_desk_set(it->ec, desk_index((desk_number(it->ec->desk) + 1) % count));
   }
}

static void
menu_cb_close(void *d, E_Menu *m, E_Menu_Item *mi)
{
   Item *it = find_id(menu_target);
   if (it) e_client_act_close_begin(it->ec);
}

static void
menu_cb_done(void *d, E_Menu *m)
{
   e_object_del(E_OBJECT(m));
   if (menu == m) menu = NULL;
}

static void
menu_add(E_Menu *m, const char *label, E_Menu_Cb cb)
{
   E_Menu_Item *mi = e_menu_item_new(m);
   e_menu_item_label_set(mi, label);
   e_menu_item_callback_set(mi, cb, NULL);
}

static void
menu_open(Item *it)
{
   int x, y;
   if (menu) e_menu_deactivate(menu);
   menu_target = it->id;
   menu = e_menu_new();
   e_menu_title_set(menu, title_of(it));
   menu_add(menu, "Activate", menu_cb_activate);
   menu_add(menu, it->ec->iconic ? "Restore" : "Minimize", menu_cb_minimize);
   menu_add(menu, it->ec->maximized ? "Unmaximize" : "Maximize", menu_cb_maximize);
   menu_add(menu, "Move to next workspace", menu_cb_workspace);
   menu_add(menu, "Close", menu_cb_close);
   e_menu_post_deactivate_callback_set(menu, menu_cb_done, NULL);
   evas_object_geometry_get(it->cell, &x, &y, NULL, NULL);
   e_menu_activate_key(menu, zone_get(), x, y, 1, 1, E_MENU_POP_DIRECTION_UP);
}

/* ---- previews ---- */

static void
mirror_deleted(void *data, Evas *e, Evas_Object *obj, void *info)
{
   Item *it = data;
   it->mirror = NULL;
   dirty_layout = EINA_TRUE;
}

static void
client_dirty(void *data, Evas_Object *obj, void *info)
{
   Item *it = data;
   if (it->mirror && !suspended) it->updates++;
}

static void
iconic_ref_set(Item *it, Eina_Bool on)
{
#ifdef BLACKSWAN_ICONIC_PREVIEW
   if (on == it->iconic_ref) return;
   it->iconic_ref = on;
   if (on) e_comp_object_iconic_preview_add(it->ec->frame);
   else if (!it->ec_gone && !e_object_is_del(E_OBJECT(it->ec))) e_comp_object_iconic_preview_del(it->ec->frame);
#endif
}

static void
mirror_eval(Item *it)
{
   if (suspended)
     {
        if (it->mirror) evas_object_del(it->mirror);
        iconic_ref_set(it, EINA_FALSE);
        return;
     }
   if (it->mirror) return;
   it->mirror = e_comp_object_util_mirror_add(it->ec->frame);
   if (!it->mirror) return;
   evas_object_event_callback_add(it->mirror, EVAS_CALLBACK_DEL, mirror_deleted, it);
   evas_object_layer_set(it->mirror, LAYER);
   evas_object_pass_events_set(it->mirror, EINA_TRUE);
   evas_object_stack_above(it->mirror, it->cell);
   /* X11 only keeps a minimized client mapped while an iconic preview reference
      is held, and the reference has to exist before the mirror is shown. */
   iconic_ref_set(it, EINA_TRUE);
   evas_object_show(it->mirror);
}

static void
source_size(Item *it, int *w, int *h)
{
   *w = *h = 0;
   if (it->mirror) evas_object_image_size_get(it->mirror, w, h);
   if (*w <= 1 || *h <= 1)
     {
        *w = MAX(1, it->ec->client.w);
        *h = MAX(1, it->ec->client.h);
     }
}

static Evas_Object *
rect(int r, int g, int b, int a)
{
   Evas_Object *o = evas_object_rectangle_add(e_comp->evas);
   evas_object_color_set(o, r, g, b, a);
   evas_object_layer_set(o, LAYER);
   return o;
}

static Evas_Object *
text(const char *s)
{
   Evas_Object *o = evas_object_text_add(e_comp->evas);
   evas_object_text_font_set(o, "Sans", 14);
   evas_object_text_text_set(o, s);
   evas_object_color_set(o, 230, 230, 230, 255);
   evas_object_layer_set(o, LAYER);
   evas_object_pass_events_set(o, EINA_TRUE);
   return o;
}

static void
cell_up(void *data, Evas *e, Evas_Object *obj, void *info)
{
   Evas_Event_Mouse_Up *ev = info;
   Item *it = data;
   if (ev->button == 1)
     {
        if (it->ec->focused && !it->ec->iconic) e_client_iconify(it->ec);
        else activate(it);
     }
   else if (ev->button == 2) e_client_act_close_begin(it->ec);
   else if (ev->button == 3) menu_open(it);
}

static void
icon_eval(Item *it)
{
   if (it->icon) evas_object_del(it->icon);
   it->icon = e_client_icon_add(it->ec, e_comp->evas);
   if (it->icon)
     {
        evas_object_layer_set(it->icon, LAYER);
        evas_object_pass_events_set(it->icon, EINA_TRUE);
        evas_object_show(it->icon);
     }
}

static void item_remove(Item *it);

static void
frame_deleted(void *data, Evas *e, Evas_Object *obj, void *info)
{
   Item *it = data;
   it->ec_gone = EINA_TRUE;
   item_remove(it);
}

static void
client_resized(void *data, Evas_Object *obj, void *info)
{
   dirty_layout = EINA_TRUE;
}

static void
item_add(E_Client *ec)
{
   Item *it = calloc(1, sizeof(Item));
   if (!it) return;
   it->ec = ec;
   it->id = next_id++;
   it->cell = rect(40, 40, 44, 255);
   evas_object_event_callback_add(it->cell, EVAS_CALLBACK_MOUSE_UP, cell_up, it);
   evas_object_show(it->cell);
   it->fallback = text("");
   it->marker = rect(90, 160, 255, 255);
   evas_object_pass_events_set(it->marker, EINA_TRUE);
   icon_eval(it);
   evas_object_smart_callback_add(ec->frame, "dirty", client_dirty, it);
   evas_object_smart_callback_add(ec->frame, "client_resize", client_resized, it);
   evas_object_event_callback_add(ec->frame, EVAS_CALLBACK_DEL, frame_deleted, it);
   mirror_eval(it);
   items = eina_list_append(items, it);
   dirty_layout = EINA_TRUE;
}

static void
item_remove(Item *it)
{
   if (menu && menu_target == it->id) e_menu_deactivate(menu);
   items = eina_list_remove(items, it);
   if (it->mirror) evas_object_del(it->mirror);
   iconic_ref_set(it, EINA_FALSE);
   if (it->ec->frame && !it->ec_gone)
     {
        evas_object_smart_callback_del_full(it->ec->frame, "dirty", client_dirty, it);
        evas_object_smart_callback_del_full(it->ec->frame, "client_resize", client_resized, it);
        evas_object_event_callback_del_full(it->ec->frame, EVAS_CALLBACK_DEL, frame_deleted, it);
     }
   if (it->icon) evas_object_del(it->icon);
   evas_object_del(it->fallback);
   evas_object_del(it->marker);
   evas_object_del(it->cell);
   free(it);
   dirty_layout = EINA_TRUE;
}

static void
preview_box(Item *it, int avail_w, int avail_h, int *w, int *h)
{
   int sw, sh;
   source_size(it, &sw, &sh);
   *h = avail_h;
   *w = (int)((double)sw * avail_h / sh + 0.5);
   if (*w > avail_w)
     {
        *w = avail_w;
        *h = (int)((double)sh * avail_w / sw + 0.5);
     }
   *w = MAX(1, *w);
   *h = MAX(1, *h);
}

static void
layout(void)
{
   E_Zone *z = zone_get();
   Eina_List *l;
   Item *it;
   int n = eina_list_count(items);
   int inner_h = BAR_HEIGHT - 2 * CELL_PAD - 2 * CELL_GAP;
   int max_total = z->w - 2 * BAR_MARGIN;
   int cell_max, total = CELL_GAP, x, y, bx, by;

   dirty_layout = EINA_FALSE;
   if (!n)
     {
        evas_object_hide(bar);
        return;
     }
   cell_max = (max_total - CELL_GAP) / n - CELL_GAP - 2 * CELL_PAD;
   cell_max = MAX(8, MIN(cell_max, inner_h * 2));
   EINA_LIST_FOREACH(items, l, it)
     {
        int w, h;
        mirror_eval(it);
        preview_box(it, cell_max, inner_h, &w, &h);
        total += MAX(w, ICON_SIZE) + 2 * CELL_PAD + CELL_GAP;
     }
   bx = z->x + (z->w - total) / 2;
   by = z->y + z->h - BAR_HEIGHT - BAR_MARGIN;
   evas_object_geometry_set(bar, bx, by, total, BAR_HEIGHT);
   evas_object_show(bar);
   evas_object_lower(bar);
   x = bx + CELL_GAP;
   y = by + CELL_GAP;
   EINA_LIST_FOREACH(items, l, it)
     {
        int w, h, cw, ch = BAR_HEIGHT - 2 * CELL_GAP;
        E_Client *ec = it->ec;
        preview_box(it, cell_max, inner_h, &w, &h);
        cw = MAX(w, ICON_SIZE) + 2 * CELL_PAD;
        evas_object_geometry_set(it->cell, x, y, cw, ch);
        if (ec->focused && !ec->iconic) evas_object_color_set(it->cell, 70, 110, 170, 255);
        else if (ec->iconic) evas_object_color_set(it->cell, 25, 25, 28, 255);
        else evas_object_color_set(it->cell, 52, 52, 58, 255);
        if (it->mirror)
          {
             evas_object_geometry_set(it->mirror, x + (cw - w) / 2, y + (ch - h) / 2, w, h);
             evas_object_hide(it->fallback);
          }
        else
          {
             evas_object_text_text_set(it->fallback, suspended ? "off" : "n/a");
             evas_object_move(it->fallback, x + 4, y + ch / 2 - 8);
             evas_object_show(it->fallback);
          }
        if (it->icon)
          {
             evas_object_geometry_set(it->icon, x + 4, y + 4, ICON_SIZE, ICON_SIZE);
             evas_object_raise(it->icon);
          }
        evas_object_geometry_set(it->marker, x, y + ch - 3, cw, 3);
        evas_object_raise(it->marker);
        if (ec->desk && !e_client_util_desk_visible(ec, e_desk_current_get(ec->zone)))
          evas_object_show(it->marker);
        else
          evas_object_hide(it->marker);
        x += cw + CELL_GAP;
     }
}

static void
reconcile(void)
{
   E_Client *ec;
   Eina_List *l, *ll;
   Item *it;
   EINA_LIST_FOREACH_SAFE(items, l, ll, it)
     if (!wanted(it->ec)) item_remove(it);
   E_CLIENT_FOREACH(ec)
     if (wanted(ec) && !find_client(ec)) item_add(ec);
}

static Eina_Bool
cb_idle(void *data)
{
   if (!zone_get()) return ECORE_CALLBACK_RENEW;
   if (!ready)
     {
        E_Zone *z = zone_get();
        Eina_Rectangle r;
        bar = rect(18, 18, 20, 255);
        EINA_RECTANGLE_SET(&r, z->x, z->y + z->h - BAR_HEIGHT - BAR_MARGIN, z->w, BAR_HEIGHT + BAR_MARGIN);
        obstacle = e_zone_obstacle_add(z, NULL, &r, EINA_FALSE);
        ready = EINA_TRUE;
     }
   if (dirty_layout)
     {
        reconcile();
        layout();
     }
   return ECORE_CALLBACK_RENEW;
}

static void
cb_hook(void *data, E_Client *ec)
{
   if (!dirty_layout && !!find_client(ec) != !!wanted(ec)) dirty_layout = EINA_TRUE;
}

static Eina_Bool
cb_client(void *data, int type, void *event)
{
   E_Event_Client *ev = event;
   E_Client *ec;
   Item *it;
   if (!ready) return ECORE_CALLBACK_RENEW;
   if (type == E_EVENT_DESK_SHOW)
     {
        dirty_layout = EINA_TRUE;
        return ECORE_CALLBACK_RENEW;
     }
   ec = ev->ec;
   if (!ec) return ECORE_CALLBACK_RENEW;
   it = find_client(ec);
   if (type == E_EVENT_CLIENT_REMOVE)
     {
        if (it) item_remove(it);
        return ECORE_CALLBACK_RENEW;
     }
   if (it && type == E_EVENT_CLIENT_PROPERTY &&
            (((E_Event_Client_Property *)event)->property & E_CLIENT_PROPERTY_ICON))
     icon_eval(it);
   dirty_layout = EINA_TRUE;
   return ECORE_CALLBACK_RENEW;
}

static void
suspend_set(Eina_Bool on)
{
   suspended = on;
   layout();
}

/* ---- test instrumentation ---- */

static void
json_str(FILE *f, const char *s)
{
   fputc('"', f);
   for (; s && *s; s++)
     {
        unsigned char c = *s;
        if (c == '"' || c == '\\') fprintf(f, "\\%c", c);
        else if (c < 0x20) fprintf(f, "\\u%04x", c);
        else fputc(c, f);
     }
   fputc('"', f);
}

/* Average a 4x4 grid of points on the mirror image itself. */
static Eina_Bool
sample(Item *it, int rgb[3])
{
   const unsigned int *px;
   int w, h, stride, i, j;
   long sum[3] = {0, 0, 0};
   if (!it->mirror || evas_object_image_native_surface_get(it->mirror)) return EINA_FALSE;
   evas_object_image_size_get(it->mirror, &w, &h);
   if (w <= 1 || h <= 1 || evas_object_image_pixels_dirty_get(it->mirror)) return EINA_FALSE;
   px = evas_object_image_data_get(it->mirror, EINA_FALSE);
   if (!px) return EINA_FALSE;
   stride = evas_object_image_stride_get(it->mirror) / 4;
   if (stride < w) stride = w;
   for (i = 0; i < 4; i++)
     for (j = 0; j < 4; j++)
       {
          unsigned int p = px[(h * (2 * i + 1) / 8) * stride + w * (2 * j + 1) / 8];
          sum[0] += (p >> 16) & 0xff;
          sum[1] += (p >> 8) & 0xff;
          sum[2] += p & 0xff;
       }
   for (i = 0; i < 3; i++) rgb[i] = sum[i] / 16;
   return EINA_TRUE;
}

static int
hash_of(Item *it)
{
   const unsigned int *px;
   int w, h, stride, i, j;
   unsigned int acc = 2166136261u;
   if (!it->mirror || evas_object_image_native_surface_get(it->mirror)) return 0;
   if (evas_object_image_pixels_dirty_get(it->mirror)) return 0;
   evas_object_image_size_get(it->mirror, &w, &h);
   px = evas_object_image_data_get(it->mirror, EINA_FALSE);
   if (!px || w <= 1 || h <= 1) return 0;
   stride = evas_object_image_stride_get(it->mirror) / 4;
   if (stride < w) stride = w;
   for (i = 0; i < 16; i++)
     for (j = 0; j < 16; j++)
       acc = (acc ^ px[(h * i / 16) * stride + w * j / 16]) * 16777619u;
   return (int)acc;
}

static void
item_json(FILE *f, Item *it, Eina_Bool pixels)
{
   E_Client *ec = it->ec;
   int sw, sh, x = 0, y = 0, w = 0, h = 0, rgb[3];
   source_size(it, &sw, &sh);
   if (it->mirror) evas_object_geometry_get(it->mirror, &x, &y, &w, &h);
   fprintf(f, "{\"id\":\"%d\",\"title\":", it->id);
   json_str(f, title_of(it));
   fprintf(f, ",\"app_id\":");
   json_str(f, app_id_of(it));
   fprintf(f, ",\"app_name\":");
   json_str(f, app_name_of(it));
   fprintf(f, ",\"icon\":\"%s\"", it->icon ? (ec->desktop && ec->desktop->icon ? "desktop" : "window") : "");
   fprintf(f, ",\"pid\":%d,\"active\":%s,\"minimized\":%s,\"maximized\":%s,\"workspace\":%d",
           (int)ec->netwm.pid, ec->focused ? "true" : "false", ec->iconic ? "true" : "false",
           ec->maximized ? "true" : "false", ec->desk ? desk_number(ec->desk) : -1);
   fprintf(f, ",\"geometry\":[%d,%d,%d,%d]", ec->x, ec->y, ec->w, ec->h);
   fprintf(f, ",\"preview\":{\"ready\":%s,\"source\":[%d,%d],\"drawn\":[%d,%d,%d,%d],\"updates\":%lu",
           it->mirror ? "true" : "false", sw, sh, x, y, w, h, it->updates);
   fprintf(f, ",\"path\":\"%s\"", !it->mirror ? "none" :
           evas_object_image_native_surface_get(it->mirror) ? "native-texture" : "shared-pixels");
   if (pixels && sample(it, rgb)) fprintf(f, ",\"rgb\":[%d,%d,%d],\"hash\":%d", rgb[0], rgb[1], rgb[2], hash_of(it));
   fprintf(f, "}}");
}

static FILE *
reply_open(const char *seq, char *tmp)
{
   snprintf(tmp, PATH_MAX + 64, "%s/reply-%s.tmp", control_dir, seq);
   return fopen(tmp, "w");
}

static void
reply_close(const char *seq, char *tmp, FILE *f)
{
   char done[PATH_MAX + 64];
   fclose(f);
   snprintf(done, sizeof(done), "%s/reply-%s.json", control_dir, seq);
   rename(tmp, done);
}

static void
snap_post(void *data, Evas *e, void *info)
{
   const unsigned int *px;
   char tmp[PATH_MAX + 64];
   FILE *f;
   Eina_Bool ok = EINA_FALSE;
   evas_event_callback_del(e_comp->evas, EVAS_CALLBACK_RENDER_POST, snap_post);
   px = evas_object_image_data_get(snap, EINA_FALSE);
   if (px)
     {
        Evas_Object *copy = evas_object_image_add(e_comp->evas);
        int w, h;
        evas_object_image_size_get(snap, &w, &h);
        evas_object_image_alpha_set(copy, EINA_FALSE);
        evas_object_image_size_set(copy, w, h);
        evas_object_image_data_copy_set(copy, (void *)px);
        ok = evas_object_image_save(copy, snap_path, NULL, NULL);
        evas_object_del(copy);
     }
   E_FREE_FUNC(snap, evas_object_del);
   f = reply_open(snap_seq, tmp);
   if (f)
     {
        fprintf(f, "{\"ok\":%s}", ok ? "true" : "false");
        reply_close(snap_seq, tmp, f);
     }
}

static void
sample_post(void *data, Evas *e, void *info)
{
   Eina_List *l;
   Item *it;
   double now = wall();
   EINA_LIST_FOREACH(items, l, it)
     {
        int rgb[3];
        if (sample(it, rgb))
          fprintf(events, "{\"event\":\"sample\",\"id\":\"%d\",\"wall\":%.4f,\"level\":%d,\"updates\":%lu}\n",
                  it->id, now, (rgb[0] + rgb[1] + rgb[2]) / 3 > 128, it->updates);
     }
}

static void
sampling_set(Eina_Bool on)
{
   if (on == sampling || !events) return;
   sampling = on;
   if (on) evas_event_callback_add(e_comp->evas, EVAS_CALLBACK_RENDER_POST, sample_post, NULL);
   else
     {
        evas_event_callback_del(e_comp->evas, EVAS_CALLBACK_RENDER_POST, sample_post);
        fflush(events);
     }
}

/* The unprivileged sandbox makes Enlightenment raise a setuid warning, which
   can interfere with workspace switching in automated runs. */
static void
dialogs_close(void)
{
   E_Client *ec;
   E_CLIENT_FOREACH(ec)
     if (eina_streq(ec->icccm.class, "_error_dialog") && eina_streq(ec->icccm.name, "E") &&
         ec->icccm.delete_request && !ec->delete_requested && ec->visible && !e_object_is_del(E_OBJECT(ec)))
       {
          e_client_act_close_begin(ec);
          return;
       }
}

static Eina_Bool
cb_control(void *data)
{
   char path[PATH_MAX + 16], line[PATH_MAX + 128], tmp[PATH_MAX + 64];
   char seq[32] = "", verb[32] = "", arg[PATH_MAX] = "";
   int a = 0, b = 0, c = 0, d = 0;
   FILE *f, *r;
   Item *it;
   Eina_List *l;
   Eina_Bool first = EINA_TRUE;

   if (dismiss_dialogs) dialogs_close();
   snprintf(path, sizeof(path), "%s/command", control_dir);
   f = fopen(path, "r");
   if (!f) return ECORE_CALLBACK_RENEW;
   if (!fgets(line, sizeof(line), f)) line[0] = 0;
   fclose(f);
   unlink(path);
   if (sscanf(line, "%31s %31s %4095s", seq, verb, arg) < 2) return ECORE_CALLBACK_RENEW;
   it = find_id(atoi(arg));

   if (!strcmp(verb, "screenshot"))
     {
        snprintf(snap_seq, sizeof(snap_seq), "%s", seq);
        snprintf(snap_path, sizeof(snap_path), "%s", arg);
        {
           E_Zone *z = zone_get();
           snap = evas_object_image_filled_add(e_comp->evas);
           evas_object_pass_events_set(snap, 1);
           evas_object_layer_set(snap, EVAS_LAYER_MAX);
           evas_object_image_snapshot_set(snap, 1);
           evas_object_geometry_set(snap, z->x, z->y, z->w, z->h);
           evas_object_show(snap);
           evas_object_image_data_update_add(snap, 0, 0, z->w, z->h);
        }
        evas_object_image_pixels_dirty_set(snap, 1);
        evas_event_callback_add(e_comp->evas, EVAS_CALLBACK_RENDER_POST, snap_post, NULL);
        ecore_evas_manual_render(e_comp->ee);
        return ECORE_CALLBACK_RENEW;
     }

   r = reply_open(seq, tmp);
   if (!r) return ECORE_CALLBACK_RENEW;
   if (!strcmp(verb, "list"))
     {
        reconcile();
        layout();
        if (!strcmp(arg, "pixels"))
          EINA_LIST_FOREACH(items, l, it)
            if (it->mirror && evas_object_image_pixels_dirty_get(it->mirror))
              {
                 ecore_evas_manual_render(e_comp->ee);
                 break;
              }
        fprintf(r, "{\"ok\":true,\"suspended\":%s,\"workspace\":%d,\"windows\":[",
                suspended ? "true" : "false", desk_number(e_desk_current_get(zone_get())));
        EINA_LIST_FOREACH(items, l, it)
          {
             if (!first) fputc(',', r);
             first = EINA_FALSE;
             item_json(r, it, !strcmp(arg, "pixels"));
          }
        fprintf(r, "]}");
     }
   else if (!strcmp(verb, "dismiss_dialogs"))
     {
        dismiss_dialogs = EINA_TRUE;
        dialogs_close();
        fprintf(r, "{\"ok\":true}");
     }
   else if (!strcmp(verb, "suspend"))
     {
        suspend_set(atoi(arg));
        fprintf(r, "{\"ok\":true}");
     }
   else if (!strcmp(verb, "sampling"))
     {
        sampling_set(atoi(arg));
        fprintf(r, "{\"ok\":true}");
     }
   else if (!strcmp(verb, "workspace"))
     {
        e_desk_show(desk_index(atoi(arg)));
        fprintf(r, "{\"ok\":true}");
     }
   else if (!it)
     fprintf(r, "{\"ok\":false,\"error\":\"unknown window\"}");
   else if (!strcmp(verb, "activate")) { activate(it); fprintf(r, "{\"ok\":true}"); }
   else if (!strcmp(verb, "minimize")) { e_client_iconify(it->ec); fprintf(r, "{\"ok\":true}"); }
   else if (!strcmp(verb, "restore")) { activate(it); fprintf(r, "{\"ok\":true}"); }
   else if (!strcmp(verb, "maximize")) { toggle_maximized(it); fprintf(r, "{\"ok\":true}"); }
   else if (!strcmp(verb, "close")) { e_client_act_close_begin(it->ec); fprintf(r, "{\"ok\":true}"); }
   else if (!strcmp(verb, "click"))
     {
        /* Feed a real pointer click through the canvas at the cell centre. */
        int x, y, w, h, button = 1;
        sscanf(line, "%*s %*s %*s %d", &button);
        evas_object_geometry_get(it->cell, &x, &y, &w, &h);
        {
           static unsigned int stamp = 0;
           stamp += 1000;
           evas_event_feed_mouse_in(e_comp->evas, stamp + 1, NULL);
           evas_event_feed_mouse_move(e_comp->evas, x + w / 2, y + h / 2, stamp + 2, NULL);
           evas_event_feed_mouse_down(e_comp->evas, button, EVAS_BUTTON_NONE, stamp + 3, NULL);
           evas_event_feed_mouse_up(e_comp->evas, button, EVAS_BUTTON_NONE, stamp + 4, NULL);
        }
        fprintf(r, "{\"ok\":true}");
     }
   else if (!strcmp(verb, "place"))
     {
        sscanf(line, "%*s %*s %*s %d %d %d %d", &a, &b, &c, &d);
        evas_object_geometry_set(it->ec->frame, a, b, c, d);
        fprintf(r, "{\"ok\":true}");
     }
   else if (!strcmp(verb, "send"))
     {
        sscanf(line, "%*s %*s %*s %d", &a);
        e_client_desk_set(it->ec, desk_index(a));
        fprintf(r, "{\"ok\":true}");
     }
   else if (!strcmp(verb, "menu"))
     {
        E_Menu_Item *mi;
        menu_open(it);
        fprintf(r, "{\"ok\":true,\"open\":%s,\"items\":[", menu && (menu->active || e_menu_is_active()) ? "true" : "false");
        if (menu)
          EINA_LIST_FOREACH(menu->items, l, mi)
            {
               if (!mi->label) continue;
               if (!first) fputc(',', r);
               first = EINA_FALSE;
               json_str(r, mi->label);
            }
        fprintf(r, "]}");
     }
   else if (!strcmp(verb, "menu_pick"))
     {
        E_Menu_Item *mi;
        char *label;
        Eina_Bool hit = EINA_FALSE;
        sscanf(line, "%*s %*s %*s %4095[^\n]", arg);
        label = arg;
        if (menu)
          EINA_LIST_FOREACH(menu->items, l, mi)
            if (mi->label && !strcmp(mi->label, label) && mi->cb.func)
              {
                 E_Menu_Cb cb = mi->cb.func;
                 hit = EINA_TRUE;
                 e_menu_deactivate(menu);
                 cb(NULL, NULL, NULL);
                 break;
              }
        if (menu) e_menu_deactivate(menu);
        fprintf(r, "{\"ok\":%s}", hit ? "true" : "false");
     }
   else
     fprintf(r, "{\"ok\":false,\"error\":\"unknown command\"}");
   reply_close(seq, tmp, r);
   dirty_layout = EINA_TRUE;
   return ECORE_CALLBACK_RENEW;
}

/* ---- module entry points ---- */

E_API E_Module_Api e_modapi = { E_MODULE_API_VERSION, "Black Swan" };

E_API void *
e_modapi_init(E_Module *m)
{
   const int types[] = { E_EVENT_CLIENT_ADD, E_EVENT_CLIENT_REMOVE, E_EVENT_CLIENT_SHOW,
      E_EVENT_CLIENT_HIDE, E_EVENT_CLIENT_RESIZE, E_EVENT_CLIENT_ICONIFY, E_EVENT_CLIENT_UNICONIFY,
      E_EVENT_CLIENT_FOCUS_IN, E_EVENT_CLIENT_FOCUS_OUT, E_EVENT_CLIENT_PROPERTY,
      E_EVENT_CLIENT_DESK_SET, E_EVENT_DESK_SHOW };
   const char *run = getenv("BLACKSWAN_RUN");
   unsigned int i;

   for (i = 0; i < EINA_C_ARRAY_LENGTH(types); i++)
     E_LIST_HANDLER_APPEND(handlers, types[i], cb_client, NULL);
   hook = e_client_hook_add(E_CLIENT_HOOK_EVAL_END, cb_hook, NULL);
   idler = ecore_idle_enterer_add(cb_idle, NULL);
   if (run && getenv("BLACKSWAN_M3_TEST"))
     {
        char path[PATH_MAX + 32];
        snprintf(control_dir, sizeof(control_dir), "%s/m3", run);
        ecore_file_mkpath(control_dir);
        snprintf(path, sizeof(path), "%s/events.jsonl", control_dir);
        events = fopen(path, "w");
        control_timer = ecore_timer_add(0.02, cb_control, NULL);
     }
   return m;
}

E_API int
e_modapi_shutdown(E_Module *m)
{
   sampling_set(EINA_FALSE);
   if (menu) e_menu_deactivate(menu);
   E_FREE_FUNC(hook, e_client_hook_del);
   E_FREE_FUNC(control_timer, ecore_timer_del);
   E_FREE_FUNC(idler, ecore_idle_enterer_del);
   E_FREE_FUNC(snap, evas_object_del);
   E_FREE_LIST(handlers, ecore_event_handler_del);
   while (items) item_remove(items->data);
   E_FREE_FUNC(bar, evas_object_del);
   E_FREE_FUNC(obstacle, e_object_del);
   if (events) fclose(events);
   events = NULL;
   ready = EINA_FALSE;
   return 1;
}

E_API int
e_modapi_save(E_Module *m)
{
   return 1;
}
