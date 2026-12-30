#include "pipewireaudio.h"

#include <pipewire/extensions/metadata.h>
#include <spa/param/props.h>
#include <spa/pod/builder.h>
#include <spa/pod/iter.h>
#include <spa/pod/parser.h>
#include <spa/utils/dict.h>
#include <spa/utils/json.h>

#include <QMetaObject>
#include <QTimer>
#include <QVariantMap>
#include <QtGlobal>

#include <cstring>

namespace {

const char *dictValue(const spa_dict *props, const char *key)
{
    return props ? spa_dict_lookup(props, key) : nullptr;
}

struct NodeBind {
    PipeWireAudio *audio = nullptr;
    uint32_t id = 0;
};

void registryGlobal(void *data, uint32_t id, uint32_t, const char *type, uint32_t, const spa_dict *props)
{
    static_cast<PipeWireAudio *>(data)->onRegistry(id, type, props);
}

void registryRemove(void *data, uint32_t id)
{
    static_cast<PipeWireAudio *>(data)->onRegistryRemove(id);
}

const pw_registry_events kRegistryEvents = {
    PW_VERSION_REGISTRY_EVENTS,
    registryGlobal,
    registryRemove,
};

void nodeInfoBound(void *data, const pw_node_info *info)
{
    auto *bind = static_cast<NodeBind *>(data);
    bind->audio->onNodeInfo(bind->id, info);
}

void nodeParamBound(void *data, int, uint32_t id, uint32_t, uint32_t, const spa_pod *param)
{
    auto *bind = static_cast<NodeBind *>(data);
    bind->audio->onNodeParam(bind->id, id, param);
}

const pw_node_events kNodeEvents = {
    PW_VERSION_NODE_EVENTS,
    nodeInfoBound,
    nodeParamBound,
};

int metadataProperty(void *data, uint32_t, const char *key, const char *type, const char *value)
{
    static_cast<PipeWireAudio *>(data)->onMetadata(key, type, value);
    return 0;
}

const pw_metadata_events kMetadataEvents = {
    PW_VERSION_METADATA_EVENTS,
    metadataProperty,
};

} // namespace

PipeWireAudio::PipeWireAudio(QObject *parent)
    : AudioProvider(parent)
{
    start();
    if (!m_core) {
        auto *retry = new QTimer(this);
        retry->setInterval(2000);
        connect(retry, &QTimer::timeout, this, [this, retry] {
            if (m_core) {
                retry->stop();
                return;
            }
            stop();
            start();
            if (m_core)
                retry->stop();
        });
        retry->start();
    }
}

PipeWireAudio::~PipeWireAudio()
{
    stop();
}

void PipeWireAudio::start()
{
    pw_init(nullptr, nullptr);
    m_loop = pw_thread_loop_new("blackswan-audio", nullptr);
    if (!m_loop)
        return;
    m_context = pw_context_new(pw_thread_loop_get_loop(m_loop), nullptr, 0);
    if (!m_context)
        return;
    pw_thread_loop_lock(m_loop);
    m_core = pw_context_connect(m_context, nullptr, 0);
    if (m_core) {
        m_registry = pw_core_get_registry(m_core, PW_VERSION_REGISTRY, 0);
        m_registryHook = new spa_hook{};
        pw_registry_add_listener(m_registry, m_registryHook, &kRegistryEvents, this);
    }
    pw_thread_loop_unlock(m_loop);
    if (m_core)
        pw_thread_loop_start(m_loop);
}

void PipeWireAudio::stop()
{
    if (m_loop)
        pw_thread_loop_stop(m_loop);
    for (auto it = m_nodes.begin(); it != m_nodes.end(); ++it)
        pw_proxy_destroy(it.value());
    m_nodes.clear();
    qDeleteAll(m_nodeHooks);
    m_nodeHooks.clear();
    if (m_metadata)
        pw_proxy_destroy(m_metadata);
    if (m_registry)
        pw_proxy_destroy(reinterpret_cast<pw_proxy *>(m_registry));
    if (m_core)
        pw_core_disconnect(m_core);
    if (m_context)
        pw_context_destroy(m_context);
    if (m_loop)
        pw_thread_loop_destroy(m_loop);
    delete m_registryHook;
    delete m_metadataHook;
    m_loop = nullptr;
    m_context = nullptr;
    m_core = nullptr;
    m_registry = nullptr;
    m_metadata = nullptr;
    m_registryHook = nullptr;
    m_metadataHook = nullptr;
    m_available = false;
    m_names.clear();
    m_nodeNames.clear();
    m_default = 0;
}

void PipeWireAudio::refresh()
{
    QMetaObject::invokeMethod(this, [this] { publish(); }, Qt::QueuedConnection);
}

void PipeWireAudio::onRegistry(uint32_t id, const char *type, const spa_dict *props)
{
    if (!type)
        return;
    if (std::strcmp(type, PW_TYPE_INTERFACE_Metadata) == 0) {
        const char *name = dictValue(props, PW_KEY_METADATA_NAME);
        if (name && std::strcmp(name, "default") == 0 && !m_metadata) {
            m_metadata = static_cast<pw_proxy *>(pw_registry_bind(m_registry, id, type, PW_VERSION_METADATA, 0));
            m_metadataHook = new spa_hook{};
            pw_proxy_add_object_listener(m_metadata, m_metadataHook, &kMetadataEvents, this);
        }
        return;
    }
    if (std::strcmp(type, PW_TYPE_INTERFACE_Node) != 0)
        return;
    const char *media = dictValue(props, PW_KEY_MEDIA_CLASS);
    if (!media || std::strcmp(media, "Audio/Sink") != 0)
        return;
    const char *nodeName = dictValue(props, PW_KEY_NODE_NAME);
    const char *label = dictValue(props, PW_KEY_NODE_DESCRIPTION);
    if (!label)
        label = dictValue(props, PW_KEY_NODE_NICK);
    if (!label)
        label = nodeName;
    {
        QMutexLocker lock(&m_mutex);
        m_names.insert(id, QString::fromUtf8(label ? label : "Output"));
        m_nodeNames.insert(id, QString::fromUtf8(nodeName ? nodeName : ""));
        if (!m_defaultName.isEmpty() && m_nodeNames.value(id) == m_defaultName)
            m_default = id;
    }
    bindNode(id);
    refresh();
}

void PipeWireAudio::bindNode(uint32_t id)
{
    if (m_nodes.contains(id) || !m_registry)
        return;
    auto *proxy = static_cast<pw_proxy *>(
        pw_registry_bind(m_registry, id, PW_TYPE_INTERFACE_Node, PW_VERSION_NODE, sizeof(NodeBind)));
    auto *bind = static_cast<NodeBind *>(pw_proxy_get_user_data(proxy));
    bind->audio = this;
    bind->id = id;
    auto *hook = new spa_hook{};
    pw_node_add_listener(reinterpret_cast<pw_node *>(proxy), hook, &kNodeEvents, bind);
    uint32_t params[] = {SPA_PARAM_Props};
    pw_node_subscribe_params(reinterpret_cast<pw_node *>(proxy), params, 1);
    m_nodes.insert(id, proxy);
    m_nodeHooks.insert(id, hook);
}

void PipeWireAudio::onRegistryRemove(uint32_t id)
{
    {
        QMutexLocker lock(&m_mutex);
        m_names.remove(id);
        m_nodeNames.remove(id);
        if (m_default == id)
            m_default = 0;
    }
    if (auto *proxy = m_nodes.take(id))
        pw_proxy_destroy(proxy);
    delete m_nodeHooks.take(id);
    refresh();
}

void PipeWireAudio::onNodeInfo(uint32_t, const pw_node_info *)
{
}

void PipeWireAudio::onNodeParam(uint32_t id, uint32_t paramId, const spa_pod *param)
{
    if (paramId != SPA_PARAM_Props || !param)
        return;
    float volume = -1;
    int mute = -1;
    bool muted = false;
    const spa_pod_prop *prop = nullptr;
    SPA_POD_OBJECT_FOREACH(reinterpret_cast<const spa_pod_object *>(param), prop) {
        if (prop->key == SPA_PROP_mute && spa_pod_get_bool(&prop->value, &muted) >= 0)
            mute = muted ? 1 : 0;
        if (prop->key == SPA_PROP_volume)
            spa_pod_get_float(&prop->value, &volume);
        if (prop->key == SPA_PROP_channelVolumes) {
            uint32_t n = 0;
            auto *values = static_cast<float *>(spa_pod_get_array(&prop->value, &n));
            if (values && n) {
                volume = 0;
                for (uint32_t i = 0; i < n; ++i)
                    volume += values[i];
                volume /= float(n);
            }
        }
    }
    QMutexLocker lock(&m_mutex);
    if (m_default == 0)
        m_default = id;
    if (id != m_default)
        return;
    if (volume >= 0)
        m_volume = qBound(0.0, double(volume), 1.0);
    if (mute >= 0)
        m_muted = mute != 0;
    lock.unlock();
    refresh();
}

void PipeWireAudio::onMetadata(const char *key, const char *, const char *value)
{
    if (!key || std::strcmp(key, "default.audio.sink") != 0 || !value)
        return;
    char name[256] = {};
    spa_json_str_object_find(value, std::strlen(value), "name", name, sizeof(name));
    QMutexLocker lock(&m_mutex);
    m_defaultName = QString::fromUtf8(name[0] ? name : value);
    m_default = 0;
    for (auto it = m_nodeNames.begin(); it != m_nodeNames.end(); ++it) {
        if (it.value() == m_defaultName)
            m_default = it.key();
    }
    lock.unlock();
    refresh();
}

void PipeWireAudio::publish()
{
    QMutexLocker lock(&m_mutex);
    m_devices.clear();
    for (auto it = m_names.begin(); it != m_names.end(); ++it) {
        m_devices.append(QVariantMap{{QStringLiteral("id"), QString::number(it.key())},
                                     {QStringLiteral("name"), it.value()}});
        if (m_default == 0)
            m_default = it.key();
    }
    m_available = m_core && !m_names.isEmpty();
    m_deviceId = m_default ? QString::number(m_default) : QString();
    m_deviceName = m_names.value(m_default);
    lock.unlock();
    emit changed();
}

void PipeWireAudio::setVolume(qreal volume)
{
    if (!m_loop || !m_default)
        return;
    volume = qBound(0.0, volume, 1.0);
    uint8_t buffer[256];
    spa_pod_builder builder = SPA_POD_BUILDER_INIT(buffer, sizeof(buffer));
    float channels[] = {float(volume), float(volume)};
    const spa_pod *param = static_cast<const spa_pod *>(spa_pod_builder_add_object(
        &builder, SPA_TYPE_OBJECT_Props, SPA_PARAM_Props,
        SPA_PROP_channelVolumes, SPA_POD_Array(sizeof(float), SPA_TYPE_Float, 2, channels)));
    pw_thread_loop_lock(m_loop);
    if (auto *proxy = m_nodes.value(m_default))
        pw_node_set_param(reinterpret_cast<pw_node *>(proxy), SPA_PARAM_Props, 0, param);
    pw_thread_loop_unlock(m_loop);
}

void PipeWireAudio::setMuted(bool muted)
{
    if (!m_loop || !m_default)
        return;
    uint8_t buffer[128];
    spa_pod_builder builder = SPA_POD_BUILDER_INIT(buffer, sizeof(buffer));
    const spa_pod *param = static_cast<const spa_pod *>(spa_pod_builder_add_object(
        &builder, SPA_TYPE_OBJECT_Props, SPA_PARAM_Props, SPA_PROP_mute, SPA_POD_Bool(muted)));
    pw_thread_loop_lock(m_loop);
    if (auto *proxy = m_nodes.value(m_default))
        pw_node_set_param(reinterpret_cast<pw_node *>(proxy), SPA_PARAM_Props, 0, param);
    pw_thread_loop_unlock(m_loop);
}

void PipeWireAudio::setDevice(const QString &id)
{
    bool ok = false;
    const uint32_t node = id.toUInt(&ok);
    if (!ok || !m_loop)
        return;
    QString nodeName;
    {
        QMutexLocker lock(&m_mutex);
        if (!m_nodeNames.contains(node))
            return;
        m_default = node;
        nodeName = m_nodeNames.value(node);
    }
    if (m_metadata && !nodeName.isEmpty()) {
        const QByteArray json = QByteArray("{\"name\":\"") + nodeName.toUtf8() + "\"}";
        pw_thread_loop_lock(m_loop);
        pw_metadata_set_property(reinterpret_cast<pw_metadata *>(m_metadata), PW_ID_CORE,
                                 "default.audio.sink", "Spa:String:JSON", json.constData());
        pw_thread_loop_unlock(m_loop);
    }
    publish();
}
