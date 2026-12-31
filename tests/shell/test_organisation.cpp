#include "taskbarorganisation.h"

#include <QTemporaryFile>
#include <QTest>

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
};

QTEST_MAIN(TestOrganisation)
#include "test_organisation.moc"
