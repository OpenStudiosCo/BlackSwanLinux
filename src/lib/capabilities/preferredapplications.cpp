#include "preferredapplications.h"

PreferredApplications::PreferredApplications(QObject *parent)
    : QObject(parent)
{
}

void PreferredApplications::refresh()
{
}

QString PreferredApplications::application(const QString &) const
{
    return {};
}

void PreferredApplications::publish(bool available, const QString &error)
{
    if (available == m_available && error == m_error)
        return;
    m_available = available;
    m_error = error;
    emit changed();
}
