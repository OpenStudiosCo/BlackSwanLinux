// Taskbar presentation geometry for Flat, Stacked and Angled layouts.
#pragma once

#include <QObject>
#include <QRectF>
#include <QString>
#include <QVariantList>
#include <QVariantMap>
#include <QVector>

class TaskbarLayout : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QString angledStyle READ angledStyle WRITE setAngledStyle NOTIFY angledStyleChanged)
    Q_PROPERTY(qreal isometricYaw READ isometricYaw WRITE setIsometricYaw NOTIFY tuningChanged)
    Q_PROPERTY(qreal isometricPitch READ isometricPitch WRITE setIsometricPitch NOTIFY tuningChanged)
    Q_PROPERTY(qreal perspectiveYaw READ perspectiveYaw WRITE setPerspectiveYaw NOTIFY tuningChanged)
    Q_PROPERTY(qreal perspectivePitch READ perspectivePitch WRITE setPerspectivePitch NOTIFY tuningChanged)
    Q_PROPERTY(qreal cameraDistance READ cameraDistance WRITE setCameraDistance NOTIFY tuningChanged)

public:
    explicit TaskbarLayout(QObject *parent = nullptr);

    static QString normalize(const QString &value);
    static QString normalizeStyle(const QString &value);
    static QRectF projectBounds(qreal width, qreal height, qreal yaw, qreal pitch, qreal roll,
                                bool perspective, qreal cameraDistance);

    QString angledStyle() const { return m_angledStyle; }
    void setAngledStyle(const QString &value);
    qreal isometricYaw() const { return m_isometricYaw; }
    void setIsometricYaw(qreal value);
    qreal isometricPitch() const { return m_isometricPitch; }
    void setIsometricPitch(qreal value);
    qreal perspectiveYaw() const { return m_perspectiveYaw; }
    void setPerspectiveYaw(qreal value);
    qreal perspectivePitch() const { return m_perspectivePitch; }
    void setPerspectivePitch(qreal value);
    qreal cameraDistance() const { return m_cameraDistance; }
    void setCameraDistance(qreal value);

    Q_INVOKABLE QVariantList place(const QString &mode, const QVariantList &widths,
                                   qreal spacing, qreal available, int focus) const;
    Q_INVOKABLE QVariantList placeCards(const QString &mode, const QString &style,
                                        const QVariantList &widths, const QVariantList &heights,
                                        qreal spacing, qreal available, int focus, int hover) const;
    Q_INVOKABLE int hitCard(const QVariantList &placed, qreal x, qreal y) const;
    Q_INVOKABLE bool containsPoint(const QVariantMap &card, qreal x, qreal y) const;

Q_SIGNALS:
    void angledStyleChanged();
    void tuningChanged();

private:
    QString m_angledStyle = QStringLiteral("isometric");
    qreal m_isometricYaw = 38;
    qreal m_isometricPitch = 12;
    qreal m_perspectiveYaw = 42;
    qreal m_perspectivePitch = 10;
    qreal m_cameraDistance = 520;
};
