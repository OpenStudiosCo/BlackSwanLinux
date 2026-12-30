// Compatibility check for the private KPipeWire structure used by PipeWireBridge.
// Run inside the sandbox so that it uses the sandbox's PipeWire.
#include "pipewirebridge.h"

#include <QQmlComponent>
#include <QQmlEngine>
#include <QSignalSpy>
#include <QTest>

#include <pipewiresourceitem.h>

class TestKPipeWire : public QObject
{
    Q_OBJECT
private Q_SLOTS:
    void rejectsOtherItems()
    {
        QQuickItem item;
        PipeWireBridge bridge;
        bridge.setItem(&item);
        QSignalSpy failed(&bridge, &PipeWireBridge::failed);
        QVERIFY(!bridge.attach());
        QCOMPARE(failed.count(), 1);
    }

    void findsStreamBehindItem()
    {
        if (!qEnvironmentVariableIsSet("BLACKSWAN_RUN"))
            QSKIP("needs the sandbox PipeWire");
        QQmlEngine engine;
        QQmlComponent component(&engine);
        component.setData("import org.kde.pipewire\nPipeWireSourceItem { allowDmaBuf: false }", QUrl());
        QScopedPointer<QObject> object(component.create());
        auto *item = qobject_cast<PipeWireSourceItem *>(object.data());
        QVERIFY2(item, qPrintable(component.errorString()));
        PipeWireBridge bridge;
        bridge.setItem(item);
        QVERIFY(!bridge.attach());
        item->setProperty("nodeId", 1u);
        QVERIFY(bridge.attach());
        bridge.setFps(10);
        bridge.setActive(false);
        bridge.setActive(true);
    }
};

QTEST_MAIN(TestKPipeWire)
#include "test_kpipewire.moc"
