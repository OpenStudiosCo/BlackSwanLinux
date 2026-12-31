#include "relationships.h"

#include <QTest>

class TestRelations : public QObject
{
    Q_OBJECT

    QVariantMap window(const QString &id, const QString &app, int pid, bool minimized = false)
    {
        return {{QStringLiteral("id"), id},
                {QStringLiteral("name"), id},
                {QStringLiteral("application"), app},
                {QStringLiteral("appId"), app},
                {QStringLiteral("pid"), pid},
                {QStringLiteral("minimized"), minimized},
                {QStringLiteral("representation"), QStringLiteral("preview")}};
    }

    QVariantMap process(int pid, int ppid, qint64 start, const QString &name, int uid = 1000)
    {
        return {{QStringLiteral("pid"), pid},
                {QStringLiteral("ppid"), ppid},
                {QStringLiteral("start"), start},
                {QStringLiteral("name"), name},
                {QStringLiteral("exe"), name},
                {QStringLiteral("uid"), uid},
                {QStringLiteral("user"), uid == 0 ? QStringLiteral("root") : QStringLiteral("paul")},
                {QStringLiteral("cpu"), 1.5},
                {QStringLiteral("rss"), 2048},
                {QStringLiteral("owned"), uid != 0}};
    }

private Q_SLOTS:
    void groupsMultipleWindowsOfOneApplication()
    {
        RelationModel model;
        model.setApplications({QVariantMap{{QStringLiteral("id"), QStringLiteral("org.kde.kate")},
                                           {QStringLiteral("name"), QStringLiteral("Kate")}}});
        model.setWindows({window(QStringLiteral("{1}"), QStringLiteral("org.kde.kate"), 10),
                          window(QStringLiteral("{2}"), QStringLiteral("org.kde.kate.desktop"), 10, true)});
        model.setProcesses({process(10, 1, 100, QStringLiteral("kate"))});
        const QVariantList rows = model.overview();
        QCOMPARE(rows.size(), 1);
        const QVariantMap app = rows.first().toMap();
        QCOMPARE(app.value(QStringLiteral("kind")).toString(), QStringLiteral("application"));
        QCOMPARE(app.value(QStringLiteral("window_count")).toInt(), 2);
        QCOMPARE(app.value(QStringLiteral("process_count")).toInt(), 1);
        QCOMPARE(app.value(QStringLiteral("minimized_count")).toInt(), 1);
        QCOMPARE(app.value(QStringLiteral("cpu")).toDouble(), 1.5);
    }

    void infersChildProcessesWithoutDoubleCounting()
    {
        RelationModel model;
        model.setApplications({QVariantMap{{QStringLiteral("id"), QStringLiteral("org.kde.konsole")},
                                           {QStringLiteral("name"), QStringLiteral("Konsole")}}});
        model.setWindows({window(QStringLiteral("{k}"), QStringLiteral("org.kde.konsole"), 20)});
        model.setProcesses({process(20, 1, 200, QStringLiteral("konsole")),
                            process(21, 20, 201, QStringLiteral("bash"))});
        const QVariantMap app = model.overview().first().toMap();
        QCOMPARE(app.value(QStringLiteral("process_count")).toInt(), 2);
        QCOMPARE(app.value(QStringLiteral("cpu")).toDouble(), 3.0);
        QCOMPARE(model.processRelation(21).value(QStringLiteral("confidence")).toString(),
                 QStringLiteral("inferred"));
    }

    void leavesUnresolvedWindowsUnassigned()
    {
        RelationModel model;
        model.setApplications({QVariantMap{{QStringLiteral("id"), QStringLiteral("org.kde.kate")},
                                           {QStringLiteral("name"), QStringLiteral("Kate")}}});
        model.setWindows({window(QStringLiteral("{x}"), QStringLiteral("unknown.app"), 30)});
        model.setProcesses({process(30, 1, 300, QStringLiteral("mystery"))});
        const QVariantList rows = model.overview();
        QCOMPARE(rows.first().toMap().value(QStringLiteral("kind")).toString(), QStringLiteral("unresolved"));
        QCOMPARE(model.windowRelation(QStringLiteral("{x}")).value(QStringLiteral("confidence")).toString(),
                 QStringLiteral("unavailable"));
    }

    void doesNotAssignAmbiguousSharedProcess()
    {
        RelationModel model;
        model.setApplications({
            QVariantMap{{QStringLiteral("id"), QStringLiteral("org.example.one")},
                        {QStringLiteral("name"), QStringLiteral("One")}},
            QVariantMap{{QStringLiteral("id"), QStringLiteral("org.example.two")},
                        {QStringLiteral("name"), QStringLiteral("Two")}},
        });
        model.setWindows({window(QStringLiteral("{a}"), QStringLiteral("org.example.one"), 40),
                          window(QStringLiteral("{b}"), QStringLiteral("org.example.two"), 40)});
        model.setProcesses({process(40, 1, 400, QStringLiteral("shared"))});
        bool background = false;
        for (const QVariant &value : model.overview()) {
            const QVariantMap group = value.toMap();
            if (group.value(QStringLiteral("kind")).toString() == QLatin1String("background"))
                background = true;
            if (group.value(QStringLiteral("kind")).toString() == QLatin1String("application"))
                QCOMPARE(group.value(QStringLiteral("process_count")).toInt(), 0);
        }
        QVERIFY(background);
    }

    void pidReuseDoesNotKeepStaleWindowAssociation()
    {
        RelationModel model;
        model.setApplications({QVariantMap{{QStringLiteral("id"), QStringLiteral("org.kde.kate")},
                                           {QStringLiteral("name"), QStringLiteral("Kate")}}});
        QVariantMap first = window(QStringLiteral("{1}"), QStringLiteral("org.kde.kate"), 50);
        first.insert(QStringLiteral("start"), 500);
        model.setWindows({first});
        model.setProcesses({process(50, 1, 500, QStringLiteral("kate"))});
        QCOMPARE(model.windowRelation(QStringLiteral("{1}")).value(QStringLiteral("process_confidence")).toString(),
                 QStringLiteral("confirmed"));
        model.setProcesses({process(50, 1, 900, QStringLiteral("other"))});
        QCOMPARE(model.windowRelation(QStringLiteral("{1}")).value(QStringLiteral("process_confidence")).toString(),
                 QStringLiteral("unavailable"));
        QCOMPARE(model.overview().first().toMap().value(QStringLiteral("process_count")).toInt(), 0);
    }

    void backgroundProcessesStaySeparate()
    {
        RelationModel model;
        model.setApplications({QVariantMap{{QStringLiteral("id"), QStringLiteral("org.kde.kate")},
                                           {QStringLiteral("name"), QStringLiteral("Kate")}}});
        model.setWindows({window(QStringLiteral("{1}"), QStringLiteral("org.kde.kate"), 10)});
        model.setProcesses({process(10, 1, 100, QStringLiteral("kate")),
                            process(11, 1, 110, QStringLiteral("pipewire")),
                            process(1, 0, 1, QStringLiteral("systemd"), 0)});
        const QVariantList rows = model.overview();
        QStringList kinds;
        for (const QVariant &value : rows)
            kinds << value.toMap().value(QStringLiteral("kind")).toString();
        QVERIFY(kinds.contains(QStringLiteral("application")));
        QVERIFY(kinds.contains(QStringLiteral("background")));
        QVERIFY(kinds.contains(QStringLiteral("system")));
    }
};

QTEST_MAIN(TestRelations)
#include "test_relations.moc"
