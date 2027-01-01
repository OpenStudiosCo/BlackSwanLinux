#include "taskbarorganisation.h"

#include <QTemporaryFile>
#include <QTest>
#include <QVariantMap>

class TestOrganisation : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void appendsNewWindowsAndDropsClosedOnes()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b")});
        QCOMPARE(org.orderedWindowIds(), QStringList({QStringLiteral("a"), QStringLiteral("b")}));
        org.sync({QStringLiteral("b"), QStringLiteral("c")});
        QCOMPARE(org.orderedWindowIds(), QStringList({QStringLiteral("b"), QStringLiteral("c")}));
    }

    void reordersWithoutUsingCompositorOrder()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        QVERIFY(org.move(QStringLiteral("c"), 0));
        QCOMPARE(org.orderedWindowIds(), QStringList({QStringLiteral("c"), QStringLiteral("a"), QStringLiteral("b")}));
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        QCOMPARE(org.orderedWindowIds(), QStringList({QStringLiteral("c"), QStringLiteral("a"), QStringLiteral("b")}));
    }

    void groupsUnrelatedWindowsAndCollapsesTheLastMember()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("kate"), QStringLiteral("konsole"), QStringLiteral("dolphin")});
        const QString stack = org.group(QStringLiteral("konsole"), QStringLiteral("kate"));
        QVERIFY(org.isStack(stack));
        QCOMPARE(org.members(stack), QStringList({QStringLiteral("kate"), QStringLiteral("konsole")}));
        QVERIFY(org.detach(QStringLiteral("konsole")));
        QVERIFY(!org.isStack(org.entryForWindow(QStringLiteral("kate"))));
        QCOMPARE(org.entryForWindow(QStringLiteral("kate")), QStringLiteral("kate"));
    }

    void ungroupRestoresIndependentEntries()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        const QString stack = org.group(QStringLiteral("b"), QStringLiteral("a"));
        QVERIFY(org.addToStack(QStringLiteral("c"), stack));
        QVERIFY(org.ungroup(stack));
        QCOMPARE(org.orderedWindowIds(), QStringList({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")}));
        QVERIFY(!org.isStack(QStringLiteral("a")));
    }

    void movingBetweenStacksKeepsSiblingWindows()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c"), QStringLiteral("d")});
        const QString first = org.group(QStringLiteral("b"), QStringLiteral("a"));
        const QString second = org.group(QStringLiteral("d"), QStringLiteral("c"));
        QVERIFY(org.addToStack(QStringLiteral("b"), second));
        QCOMPARE(org.entryForWindow(QStringLiteral("a")), QStringLiteral("a"));
        QVERIFY(org.isStack(second));
        QCOMPARE(org.members(second), QStringList({QStringLiteral("c"), QStringLiteral("d"), QStringLiteral("b")}));
        QVERIFY(!org.isStack(first) || org.members(first) == QStringList({QStringLiteral("a")}));
    }

    void persistsAcrossReloadWithoutInventingMembership()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b")});
        org.group(QStringLiteral("b"), QStringLiteral("a"));
        QTemporaryFile file;
        QVERIFY(file.open());
        const QString path = file.fileName();
        file.close();
        QVERIFY(org.save(path));

        TaskbarOrganisation restored;
        QVERIFY(restored.load(path));
        restored.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        QVERIFY(restored.isStack(restored.entryForWindow(QStringLiteral("a"))));
        QCOMPARE(restored.entryForWindow(QStringLiteral("c")), QStringLiteral("c"));
    }

    void ignoresEmptyWindowIdsDuringSync()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QString(), QStringLiteral("b")});
        QCOMPARE(org.orderedWindowIds(), QStringList({QStringLiteral("a"), QStringLiteral("b")}));
        const QString stack = org.group(QStringLiteral("b"), QStringLiteral("a"));
        org.sync({QStringLiteral("a"), QString(), QStringLiteral("b")});
        QVERIFY(org.isStack(stack));
        QCOMPARE(org.members(stack), QStringList({QStringLiteral("a"), QStringLiteral("b")}));
        QVERIFY(org.invariantErrors({QStringLiteral("a"), QStringLiteral("b")}).isEmpty());
    }

    void representativePrefersActiveShownMember()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        const QString stack = org.group(QStringLiteral("b"), QStringLiteral("a"));
        QCOMPARE(org.representative(stack, {QStringLiteral("a"), QStringLiteral("b")}, QStringLiteral("b")),
                 QStringLiteral("b"));
        QCOMPARE(org.representative(stack, {QStringLiteral("a"), QStringLiteral("b")}, QString()),
                 QStringLiteral("a"));
        QCOMPARE(org.representative(stack, {QStringLiteral("b")}, QStringLiteral("c")),
                 QStringLiteral("b"));
        QCOMPARE(org.representative(stack, {}, QString()), QStringLiteral("a"));
    }

    void closingAMemberKeepsTheRemainingStackAccounted()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c"), QStringLiteral("d")});
        const QString stack = org.group(QStringLiteral("b"), QStringLiteral("a"));
        QVERIFY(org.addToStack(QStringLiteral("c"), stack));
        org.sync({QStringLiteral("a"), QStringLiteral("c"), QStringLiteral("d")});
        QVERIFY(org.isStack(stack));
        QCOMPARE(org.members(stack), QStringList({QStringLiteral("a"), QStringLiteral("c")}));
        QCOMPARE(org.entryForWindow(QStringLiteral("d")), QStringLiteral("d"));
        QVERIFY(org.invariantErrors({QStringLiteral("a"), QStringLiteral("c"), QStringLiteral("d")}).isEmpty());
        org.sync({QStringLiteral("c"), QStringLiteral("d")});
        QVERIFY(!org.isStack(org.entryForWindow(QStringLiteral("c"))));
        QCOMPARE(org.entryForWindow(QStringLiteral("c")), QStringLiteral("c"));
        QVERIFY(org.invariantErrors({QStringLiteral("c"), QStringLiteral("d")}).isEmpty());
    }

    void focusIndependentSyncPreservesManualOrderAndStacks()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("kate1"), QStringLiteral("dolphin"), QStringLiteral("konsole"), QStringLiteral("kate2")});
        QVERIFY(org.move(QStringLiteral("konsole"), 0));
        const QString stack = org.group(QStringLiteral("kate2"), QStringLiteral("kate1"));
        const QStringList order = org.orderedWindowIds();
        org.sync({QStringLiteral("kate2"), QStringLiteral("konsole"), QStringLiteral("kate1"), QStringLiteral("dolphin")});
        QCOMPARE(org.orderedWindowIds(), order);
        QVERIFY(org.isStack(stack));
        QVERIFY(org.invariantErrors(order).isEmpty());
    }

    void seededStressKeepsInventoryInvariants()
    {
        const QList<quint32> seeds{1, 7, 13, 29, 41, 53, 67, 79, 97, 101};
        int operations = 0;
        for (quint32 seed : seeds) {
            TaskbarOrganisation org;
            QStringList live;
            quint32 state = seed;
            auto next = [&]() {
                state = state * 1664525u + 1013904223u;
                return state;
            };
            for (int i = 0; i < 1000; ++i) {
                const int action = int(next() % 8);
                if ((action == 0 || live.size() < 2) && live.size() < 8) {
                    const QString id = QStringLiteral("w%1").arg(next() % 32);
                    if (!live.contains(id))
                        live.push_back(id);
                } else if (action == 1 && !live.isEmpty()) {
                    live.removeAt(int(next() % quint32(live.size())));
                } else if (action == 2 && live.size() >= 2) {
                    org.sync(live);
                    org.group(live.at(int(next() % quint32(live.size()))),
                              live.at(int(next() % quint32(live.size()))));
                } else if (action == 3 && !live.isEmpty()) {
                    org.sync(live);
                    const QString id = live.at(int(next() % quint32(live.size())));
                    if (org.isStack(org.entryForWindow(id)))
                        org.detach(id);
                } else if (action == 4 && !org.entries().isEmpty()) {
                    org.sync(live);
                    const QVariantMap row = org.entries().at(int(next() % quint32(org.entries().size()))).toMap();
                    org.move(row.value(QStringLiteral("id")).toString(), int(next() % 8));
                } else if (action == 5 && !org.entries().isEmpty()) {
                    org.sync(live);
                    const QVariantMap row = org.entries().at(0).toMap();
                    if (row.value(QStringLiteral("stack")).toBool())
                        org.ungroup(row.value(QStringLiteral("id")).toString());
                }
                org.sync(live);
                QVERIFY2(org.invariantErrors(live).isEmpty(), qPrintable(org.invariantErrors(live).join(QLatin1Char(';'))));
                ++operations;
            }
        }
        QVERIFY(operations >= 10000);
    }

    void emptyInventoryHasNoEntries()
    {
        TaskbarOrganisation org;
        QVERIFY(org.entries().isEmpty());
        QVERIFY(org.orderedWindowIds().isEmpty());
        QVERIFY(org.invariantErrors({}).isEmpty());
        QCOMPARE(org.representative(QStringLiteral("missing"), {}, QString()), QString());
    }

    void singleWindowStaysIndependent()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("only")});
        QCOMPARE(org.entryForWindow(QStringLiteral("only")), QStringLiteral("only"));
        QVERIFY(!org.isStack(QStringLiteral("only")));
        QVERIFY(org.invariantErrors({QStringLiteral("only")}).isEmpty());
    }

    void duplicateSyncDoesNotReorderOrInventStacks()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        const QString stack = org.group(QStringLiteral("b"), QStringLiteral("a"));
        QVERIFY(org.move(QStringLiteral("c"), 0));
        const QStringList order = org.orderedWindowIds();
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        QCOMPARE(org.orderedWindowIds(), order);
        QVERIFY(org.isStack(stack));
        QVERIFY(org.invariantErrors(order).isEmpty());
    }

    void unknownIdentifiersAreRejected()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b")});
        QCOMPARE(org.group(QStringLiteral("missing"), QStringLiteral("a")), QString());
        QVERIFY(!org.addToStack(QStringLiteral("missing"), QStringLiteral("stack:1")));
        QVERIFY(!org.detach(QStringLiteral("missing")));
        QVERIFY(!org.move(QStringLiteral("missing"), 0));
        QVERIFY(!org.ungroup(QStringLiteral("missing")));
        QVERIFY(org.invariantErrors({QStringLiteral("a"), QStringLiteral("b")}).isEmpty());
    }

    void identifierLifecycleKeepsRemainingWindows()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("old"), QStringLiteral("keep")});
        org.sync({QStringLiteral("keep"), QStringLiteral("new")});
        QCOMPARE(org.entryForWindow(QStringLiteral("keep")), QStringLiteral("keep"));
        QCOMPARE(org.entryForWindow(QStringLiteral("new")), QStringLiteral("new"));
        QVERIFY(org.entryForWindow(QStringLiteral("old")).isEmpty());
        QVERIFY(org.invariantErrors({QStringLiteral("keep"), QStringLiteral("new")}).isEmpty());
    }

    void multipleStacksStayIndependent()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c"),
                  QStringLiteral("d"), QStringLiteral("e")});
        const QString first = org.group(QStringLiteral("b"), QStringLiteral("a"));
        const QString second = org.group(QStringLiteral("d"), QStringLiteral("c"));
        QVERIFY(org.addToStack(QStringLiteral("e"), first));
        QVERIFY(org.isStack(first));
        QVERIFY(org.isStack(second));
        QCOMPARE(org.members(first), QStringList({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("e")}));
        QCOMPARE(org.members(second), QStringList({QStringLiteral("c"), QStringLiteral("d")}));
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c"), QStringLiteral("e")});
        QVERIFY(org.isStack(first));
        QVERIFY(!org.isStack(org.entryForWindow(QStringLiteral("c"))));
        QCOMPARE(org.entryForWindow(QStringLiteral("c")), QStringLiteral("c"));
        QVERIFY(org.invariantErrors({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c"),
                                     QStringLiteral("e")}).isEmpty());
    }

    void representativeFallsBackWhenNoMemberIsShown()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b")});
        const QString stack = org.group(QStringLiteral("b"), QStringLiteral("a"));
        QCOMPARE(org.representative(stack, {}, QStringLiteral("gone")), QStringLiteral("a"));
        QCOMPARE(org.representative(stack, {QStringLiteral("b")}, QStringLiteral("a")), QStringLiteral("b"));
    }

    void closingRepresentativeKeepsStackIdentity()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        const QString stack = org.group(QStringLiteral("b"), QStringLiteral("a"));
        QVERIFY(org.addToStack(QStringLiteral("c"), stack));
        const int position = org.indexOf(stack);
        org.sync({QStringLiteral("b"), QStringLiteral("c")});
        QVERIFY(org.isStack(stack));
        QCOMPARE(org.indexOf(stack), position);
        QCOMPARE(org.representative(stack, {QStringLiteral("b"), QStringLiteral("c")}, QString()),
                 QStringLiteral("b"));
        QVERIFY(org.invariantErrors({QStringLiteral("b"), QStringLiteral("c")}).isEmpty());
    }

    void minimisedOrInactiveMembersStayOwned()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")});
        const QString stack = org.group(QStringLiteral("b"), QStringLiteral("a"));
        QCOMPARE(org.representative(stack, {QStringLiteral("a"), QStringLiteral("b")}, QString()),
                 QStringLiteral("a"));
        QCOMPARE(org.entryForWindow(QStringLiteral("b")), stack);
        QVERIFY(org.invariantErrors({QStringLiteral("a"), QStringLiteral("b"), QStringLiteral("c")}).isEmpty());
    }

    void staleIdentifiersAreIgnoredAfterReuseWindow()
    {
        TaskbarOrganisation org;
        org.sync({QStringLiteral("old")});
        org.sync({QStringLiteral("new")});
        QVERIFY(org.entryForWindow(QStringLiteral("old")).isEmpty());
        QCOMPARE(org.entryForWindow(QStringLiteral("new")), QStringLiteral("new"));
        QVERIFY(!org.detach(QStringLiteral("old")));
        QVERIFY(org.invariantErrors({QStringLiteral("new")}).isEmpty());
    }
};

QTEST_MAIN(TestOrganisation)
#include "test_organisation.moc"
