// Default output volume and devices from PipeWire.
#pragma once

#include "audioprovider.h"

#include <pipewire/pipewire.h>

#include <QHash>
#include <QMutex>

class PipeWireAudio : public AudioProvider
{
    Q_OBJECT
public:
    explicit PipeWireAudio(QObject *parent = nullptr);
    ~PipeWireAudio() override;
    void setVolume(qreal volume) override;
    void setMuted(bool muted) override;
    void setDevice(const QString &id) override;
    void refresh() override;

    void onRegistry(uint32_t id, const char *type, const struct spa_dict *props);
    void onRegistryRemove(uint32_t id);
    void onNodeInfo(uint32_t id, const struct pw_node_info *info);
    void onNodeParam(uint32_t id, uint32_t paramId, const struct spa_pod *param);
    void onMetadata(const char *key, const char *type, const char *value);
    void publish();

private:
    void start();
    void stop();
    void bindNode(uint32_t id);

    pw_thread_loop *m_loop = nullptr;
    pw_context *m_context = nullptr;
    pw_core *m_core = nullptr;
    pw_registry *m_registry = nullptr;
    pw_proxy *m_metadata = nullptr;
    spa_hook *m_registryHook = nullptr;
    spa_hook *m_metadataHook = nullptr;
    QHash<uint32_t, pw_proxy *> m_nodes;
    QHash<uint32_t, spa_hook *> m_nodeHooks;
    QHash<uint32_t, QString> m_names;
    QHash<uint32_t, QString> m_nodeNames;
    uint32_t m_default = 0;
    QString m_defaultName;
    QMutex m_mutex;
};
