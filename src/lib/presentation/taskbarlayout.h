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
    Q_PROPERTY(qreal isometricFace READ isometricFace WRITE setIsometricFace NOTIFY tuningChanged)
    Q_PROPERTY(qreal isometricThickness READ isometricThickness WRITE setIsometricThickness NOTIFY tuningChanged)
    Q_PROPERTY(qreal isometricDepth READ isometricDepth WRITE setIsometricDepth NOTIFY tuningChanged)
    Q_PROPERTY(qreal isometricRise READ isometricRise WRITE setIsometricRise NOTIFY tuningChanged)
    Q_PROPERTY(qreal isometricOverlap READ isometricOverlap WRITE setIsometricOverlap NOTIFY tuningChanged)
    Q_PROPERTY(int isometricRiseCap READ isometricRiseCap WRITE setIsometricRiseCap NOTIFY tuningChanged)
    Q_PROPERTY(QString isometricPreset READ isometricPreset WRITE setIsometricPreset NOTIFY tuningChanged)
    Q_PROPERTY(qreal perspectiveYaw READ perspectiveYaw WRITE setPerspectiveYaw NOTIFY tuningChanged)
    Q_PROPERTY(qreal perspectivePitch READ perspectivePitch WRITE setPerspectivePitch NOTIFY tuningChanged)
    Q_PROPERTY(qreal cameraDistance READ cameraDistance WRITE setCameraDistance NOTIFY tuningChanged)
    Q_PROPERTY(QString orientation READ orientation WRITE setOrientation NOTIFY tuningChanged)
    Q_PROPERTY(bool mirror READ mirror WRITE setMirror NOTIFY tuningChanged)

public:
    explicit TaskbarLayout(QObject *parent = nullptr);

    static QString normalize(const QString &value);
    static QString normalizeStyle(const QString &value);
    static QString normalizePreset(const QString &value);
    static QRectF projectBounds(qreal width, qreal height, qreal yaw, qreal pitch, qreal roll,
                                bool perspective, qreal cameraDistance);
    static QVariantMap projectIsometric(qreal width, qreal height, qreal faceDeg, qreal thickness);
    static bool containsPolygon(const QVariantList &polygon, qreal x, qreal y);

    QString angledStyle() const { return m_angledStyle; }
    void setAngledStyle(const QString &value);
    qreal isometricYaw() const { return m_isometricYaw; }
    void setIsometricYaw(qreal value);
    qreal isometricPitch() const { return m_isometricPitch; }
    void setIsometricPitch(qreal value);
    qreal isometricFace() const { return m_isometricFace; }
    void setIsometricFace(qreal value);
    qreal isometricThickness() const { return m_isometricThickness; }
    void setIsometricThickness(qreal value);
    qreal isometricDepth() const { return m_isometricDepth; }
    void setIsometricDepth(qreal value);
    qreal isometricRise() const { return m_isometricRise; }
    void setIsometricRise(qreal value);
    qreal isometricOverlap() const { return m_isometricOverlap; }
    void setIsometricOverlap(qreal value);
    int isometricRiseCap() const { return m_isometricRiseCap; }
    void setIsometricRiseCap(int value);
    QString isometricPreset() const { return m_isometricPreset; }
    void setIsometricPreset(const QString &value);
    qreal perspectiveYaw() const { return m_perspectiveYaw; }
    void setPerspectiveYaw(qreal value);
    qreal perspectivePitch() const { return m_perspectivePitch; }
    void setPerspectivePitch(qreal value);
    qreal cameraDistance() const { return m_cameraDistance; }
    void setCameraDistance(qreal value);
    QString orientation() const { return m_orientation; }
    void setOrientation(const QString &value);
    bool mirror() const { return m_mirror; }
    void setMirror(bool value);

    Q_INVOKABLE void applyIsometricPreset(const QString &value);
    Q_INVOKABLE QVariantList place(const QString &mode, const QVariantList &widths,
                                   qreal spacing, qreal available, int focus) const;
    Q_INVOKABLE QVariantList placeCards(const QString &mode, const QString &style,
                                        const QVariantList &widths, const QVariantList &heights,
                                        qreal spacing, qreal available, int focus, int hover) const;
    Q_INVOKABLE int hitCard(const QVariantList &placed, qreal x, qreal y) const;
    Q_INVOKABLE bool containsPoint(const QVariantMap &card, qreal x, qreal y) const;
    Q_INVOKABLE qreal projectedOverflow(qreal faceHeight, qreal faceWidth) const;

Q_SIGNALS:
    void angledStyleChanged();
    void tuningChanged();

private:
    QString m_angledStyle = QStringLiteral("isometric");
    qreal m_isometricYaw = 0;
    qreal m_isometricPitch = 30;
    qreal m_isometricFace = 30;
    qreal m_isometricThickness = 4;
    qreal m_isometricDepth = 18;
    qreal m_isometricRise = 11;
    qreal m_isometricOverlap = 0.34;
    int m_isometricRiseCap = 3;
    QString m_isometricPreset = QStringLiteral("taskbar");
    qreal m_perspectiveYaw = 42;
    qreal m_perspectivePitch = 10;
    qreal m_cameraDistance = 520;
    QString m_orientation = QStringLiteral("horizontal");
    bool m_mirror = false;
};
