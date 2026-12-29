// Native OpenGL benchmark workloads: a rotating HSL cube, a cube swarm and a
// procedural fragment field.
//
//   glwork cube|swarm|field [--size WxH] [--fps N] [--vsync 0|1] [--count N]
//       [--complexity N] [--seed N] [--no-instancing] [--id NAME] [--stats FILE]
//       [--pulse MS] [--seconds N]
//
// --fps 0 renders as fast as presentation allows. With --stats the process
// appends one JSON object per second. When --stats is given, the file
// STATS.pulse containing a period in milliseconds switches a black/white
// latency pattern on or off.
#include <QCommandLineParser>
#include <QDateTime>
#include <QFile>
#include <QGuiApplication>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMatrix4x4>
#include <QOpenGLContext>
#include <QOpenGLFunctions>
#include <QOpenGLFunctions_3_3_Core>
#include <QImage>
#include <QWindow>
#include <QScreen>
#include <QSurfaceFormat>
#include <QTimer>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>

using Clock = std::chrono::steady_clock;

static double ms(Clock::duration d) { return std::chrono::duration<double, std::milli>(d).count(); }
static double wall() { return QDateTime::currentMSecsSinceEpoch() / 1000.0; }

struct Options {
    QString mode, id, stats;
    QSize size{960, 540};
    double fps = 0;
    bool vsync = true, instancing = true;
    int count = 1, complexity = 0, pulse = 0;
    unsigned seed = 1;
};

struct Instance { float offset[4], spin[4], tint[4]; };

// Keeps every sample at ordinary frame rates and a uniform subset above that.
struct Samples {
    std::vector<double> values;
    int count = 0, stride = 1;
    void add(double v)
    {
        if (count++ % stride) return;
        values.push_back(v);
        if (values.size() >= 1000) {
            for (size_t i = 0; i < 500; ++i) values[i] = values[2 * i];
            values.resize(500);
            stride *= 2;
        }
    }
    void clear() { values.clear(); count = 0; stride = 1; }
};

static QByteArray readShader(const QString &name)
{
    QFile f(QStringLiteral(":/shaders/") + name);
    if (!f.open(QIODevice::ReadOnly)) qFatal("missing shader %s", qPrintable(name));
    return f.readAll();
}

class Work : public QWindow, protected QOpenGLFunctions_3_3_Core
{
public:
    explicit Work(Options o) : m_o(std::move(o))
    {
        setTitle(QStringLiteral("BlackSwanGL ") + m_o.id);
        setSurfaceType(QSurface::OpenGLSurface);
        setFormat(QSurfaceFormat::defaultFormat());
        setFlags(Qt::Window | Qt::FramelessWindowHint);
        resize(m_o.size);
        m_pulse = m_o.pulse;
        if (!m_o.stats.isEmpty()) {
            m_out.setFileName(m_o.stats);
            if (!m_out.open(QIODevice::WriteOnly | QIODevice::Append)) qFatal("cannot open stats file");
        }
        m_tick.setSingleShot(true);
        m_tick.setTimerType(Qt::PreciseTimer);
        connect(&m_tick, &QTimer::timeout, this, [this] { render(); });
        m_ctx.setFormat(QSurfaceFormat::defaultFormat());
        if (!m_ctx.create()) qFatal("cannot create an OpenGL context");
        connect(&m_report, &QTimer::timeout, this, &Work::report);
        m_report.start(1000);
    }

    void capture(const QString &file) { m_capture = file; }

protected:
    void exposeEvent(QExposeEvent *) override
    {
        if (isExposed() && !m_tick.isActive()) m_tick.start(0);
    }

    void render()
    {
        if (!isExposed()) {
            m_tick.start(100);
            return;
        }
        if (!m_ctx.makeCurrent(this)) qFatal("cannot make the OpenGL context current");
        if (!m_ready) {
            m_ready = true;
            initializeGL();
        }
        glBindFramebuffer(GL_FRAMEBUFFER, 0);
        // Some EGL platforms leave the window surface without a draw buffer.
        glDrawBuffer(GL_BACK);
        glReadBuffer(GL_BACK);
        paintGL();
        if (!m_capture.isEmpty()) {
            const qreal dpr = devicePixelRatio();
            QImage img(int(width() * dpr), int(height() * dpr), QImage::Format_RGBA8888);
            glReadPixels(0, 0, img.width(), img.height(), GL_RGBA, GL_UNSIGNED_BYTE, img.bits());
            img.flipped(Qt::Vertical).save(m_capture);
            m_capture.clear();
        }
        m_ctx.swapBuffers(this);
        swapped();
    }

    void initializeGL()
    {
        if (!initializeOpenGLFunctions()) qFatal("OpenGL 3.3 core is unavailable");
        const QString renderer = QString::fromLatin1(reinterpret_cast<const char *>(glGetString(GL_RENDERER)));
        const QString vendor = QString::fromLatin1(reinterpret_cast<const char *>(glGetString(GL_VENDOR)));
        bool software = false;
        for (const char *s : {"llvmpipe", "softpipe", "swrast", "software", "SwiftShader"})
            software |= renderer.contains(QLatin1String(s), Qt::CaseInsensitive);

        const bool field = m_o.mode == QLatin1String("field");
        m_program = program(field ? "field.vert" : "cube.vert", field ? "field.frag" : "cube.frag");
        glGenVertexArrays(1, &m_vao);
        glBindVertexArray(m_vao);
        m_instanced = !field && m_o.instancing;
        if (!field) buildCubes();
        glGenQueries(kQueries, m_queries);

        emitEvent({
            {"event", "ready"}, {"mode", m_o.mode}, {"api", "OpenGL"},
            {"version", QString::fromLatin1(reinterpret_cast<const char *>(glGetString(GL_VERSION)))},
            {"vendor", vendor}, {"renderer", renderer},
            {"acceleration", software ? "software" : "hardware"},
            {"platform", QGuiApplication::platformName()},
            {"count", field ? 0 : m_o.count}, {"complexity", m_o.complexity},
            {"instanced", m_instanced}, {"target_fps", m_o.fps}, {"vsync", m_o.vsync},
            {"refresh", screen() ? screen()->refreshRate() : 0.0},
            {"size", QJsonArray{width(), height()}},
        });
        m_start = m_last = m_deadline = m_reportAt = Clock::now();
    }

    void paintGL()
    {
        const auto begin = Clock::now();
        const double t = ms(begin - m_start) / 1000.0;
        const qreal dpr = devicePixelRatio();
        const int w = int(width() * dpr), h = int(height() * dpr);
        glViewport(0, 0, w, h);
        collectQueries();
        GLuint query = m_queries[m_queryIndex];
        const bool measure = !m_pending[m_queryIndex];
        if (measure) glBeginQuery(GL_TIME_ELAPSED, query);

        if (m_pulse > 0) {
            const qint64 now = QDateTime::currentMSecsSinceEpoch();
            const int level = int((now / m_pulse) % 2);
            if (level != m_level) {
                m_level = level;
                emitEvent({{"event", "pulse"}, {"level", level}});
            }
            glClearColor(level, level, level, 1);
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        } else {
            glClearColor(0.06f, 0.06f, 0.08f, 1);
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
            glUseProgram(m_program);
            glBindVertexArray(m_vao);
            glUniform1f(loc("time"), float(t));
            glUniform1i(loc("complexity"), m_o.complexity);
            const float aspect = float(w) / float(std::max(h, 1));
            if (m_o.mode == QLatin1String("field")) {
                glDisable(GL_DEPTH_TEST);
                glUniform1f(loc("aspect"), aspect);
                glDrawArrays(GL_TRIANGLES, 0, 3);
            } else {
                glEnable(GL_DEPTH_TEST);
                glEnable(GL_CULL_FACE);
                QMatrix4x4 vp;
                vp.perspective(50.0f, aspect, 0.1f, 500.0f);
                vp.lookAt(QVector3D(0, 0, m_distance), QVector3D(), QVector3D(0, 1, 0));
                glUniformMatrix4fv(loc("viewProjection"), 1, GL_FALSE, vp.constData());
                glUniform1f(loc("lit"), m_o.mode == QLatin1String("swarm") ? 1.0f : 0.0f);
                if (m_instanced) {
                    glDrawElementsInstanced(GL_TRIANGLES, 36, GL_UNSIGNED_SHORT, nullptr, GLsizei(m_instances.size()));
                } else {
                    for (const Instance &i : m_instances) {
                        m_ctx.functions()->glVertexAttrib4fv(3, i.offset);
                        m_ctx.functions()->glVertexAttrib4fv(4, i.spin);
                        m_ctx.functions()->glVertexAttrib4fv(5, i.tint);
                        glDrawElements(GL_TRIANGLES, 36, GL_UNSIGNED_SHORT, nullptr);
                    }
                }
            }
        }
        if (measure) {
            glEndQuery(GL_TIME_ELAPSED);
            m_pending[m_queryIndex] = true;
            m_queryIndex = (m_queryIndex + 1) % kQueries;
        }
        m_cpu.add(ms(Clock::now() - begin));
    }

private:
    static constexpr int kQueries = 4;

    GLint loc(const char *name) { return glGetUniformLocation(m_program, name); }

    GLuint compile(GLenum type, const char *file)
    {
        QByteArray src = "#version 330 core\n" + readShader("common.glsl") + readShader(file);
        const char *p = src.constData();
        GLuint s = glCreateShader(type);
        glShaderSource(s, 1, &p, nullptr);
        glCompileShader(s);
        GLint ok = 0;
        glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
        if (!ok) {
            char log[2048];
            glGetShaderInfoLog(s, sizeof log, nullptr, log);
            qFatal("%s: %s", file, log);
        }
        return s;
    }

    GLuint program(const char *v, const char *f)
    {
        GLuint p = glCreateProgram();
        glAttachShader(p, compile(GL_VERTEX_SHADER, v));
        glAttachShader(p, compile(GL_FRAGMENT_SHADER, f));
        glLinkProgram(p);
        GLint ok = 0;
        glGetProgramiv(p, GL_LINK_STATUS, &ok);
        if (!ok) qFatal("shader link failed");
        return p;
    }

    void buildCubes()
    {
        std::vector<float> verts;
        std::vector<unsigned short> idx;
        const QVector3D normals[6] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};
        for (const QVector3D &n : normals) {
            QVector3D u = std::abs(n.y()) > 0.5f ? QVector3D(1, 0, 0) : QVector3D::crossProduct(QVector3D(0, 1, 0), n);
            QVector3D v = QVector3D::crossProduct(n, u);
            const auto base = (unsigned short)(verts.size() / 9);
            for (auto [a, b] : {std::pair{-1, -1}, {1, -1}, {1, 1}, {-1, 1}}) {
                QVector3D p = n + u * float(a) + v * float(b);
                // HSL coordinates follow the cube's position.
                float hue = (p.x() + 1) * 0.2f + (p.z() + 1) * 0.2f;
                float sat = 0.65f + 0.35f * (p.x() + 1) / 2;
                float light = 0.3f + 0.45f * (p.y() + 1) / 2;
                verts.insert(verts.end(), {p.x(), p.y(), p.z(), n.x(), n.y(), n.z(), hue, sat, light});
            }
            for (int i : {0, 1, 2, 0, 2, 3}) idx.push_back(base + i);
        }
        GLuint buffers[3];
        glGenBuffers(3, buffers);
        glBindBuffer(GL_ARRAY_BUFFER, buffers[0]);
        glBufferData(GL_ARRAY_BUFFER, verts.size() * sizeof(float), verts.data(), GL_STATIC_DRAW);
        for (int i = 0; i < 3; ++i) {
            glEnableVertexAttribArray(i);
            glVertexAttribPointer(i, 3, GL_FLOAT, GL_FALSE, 9 * sizeof(float), (void *)(i * 3 * sizeof(float)));
        }
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, buffers[1]);
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, idx.size() * sizeof(unsigned short), idx.data(), GL_STATIC_DRAW);

        if (m_o.mode == QLatin1String("cube")) {
            m_instances.push_back({{0, 0, 0, 1}, {0.7f, 1.1f, 0.4f, 0}, {0, 0, 0, 0}});
            m_distance = 4.5f;
        } else {
            std::mt19937 rng(m_o.seed);
            auto uniform = [&](float a, float b) { return a + (b - a) * float(rng() / 4294967296.0); };
            const float extent = std::cbrt(float(m_o.count)) * 1.6f;
            for (int i = 0; i < m_o.count; ++i) {
                Instance in{};
                for (int k = 0; k < 3; ++k) {
                    in.offset[k] = uniform(-extent, extent);
                    in.spin[k] = uniform(-2.5f, 2.5f);
                }
                in.offset[3] = uniform(0.3f, 0.6f);
                in.spin[3] = uniform(0, 6.28f);
                in.tint[0] = uniform(0, 1);
                m_instances.push_back(in);
            }
            m_distance = extent * 2.6f + 2;
        }
        if (m_instanced) {
            glBindBuffer(GL_ARRAY_BUFFER, buffers[2]);
            glBufferData(GL_ARRAY_BUFFER, m_instances.size() * sizeof(Instance), m_instances.data(), GL_STATIC_DRAW);
            for (int i = 0; i < 3; ++i) {
                glEnableVertexAttribArray(3 + i);
                glVertexAttribPointer(3 + i, 4, GL_FLOAT, GL_FALSE, sizeof(Instance), (void *)(i * 4 * sizeof(float)));
                glVertexAttribDivisor(3 + i, 1);
            }
        }
    }

    void collectQueries()
    {
        for (int i = 0; i < kQueries; ++i) {
            if (!m_pending[i]) continue;
            GLint ready = 0;
            glGetQueryObjectiv(m_queries[i], GL_QUERY_RESULT_AVAILABLE, &ready);
            if (!ready) continue;
            GLuint64 ns = 0;
            glGetQueryObjectui64v(m_queries[i], GL_QUERY_RESULT, &ns);
            m_gpu.add(ns / 1e6);
            m_pending[i] = false;
        }
    }

    void swapped()
    {
        const auto now = Clock::now();
        m_frames.add(ms(now - m_last));
        m_last = now;
        if (m_o.fps <= 0) {
            // swapBuffers() paces vsynced rendering; requestUpdate() would add a second gate.
            m_tick.start(0);
            return;
        }
        const auto period = std::chrono::duration_cast<Clock::duration>(std::chrono::duration<double>(1.0 / m_o.fps));
        m_deadline += period;
        if (m_deadline < now) m_deadline = now;
        m_tick.start(std::max(0, int(ms(m_deadline - now))));
    }

    void report()
    {
        if (!m_o.stats.isEmpty()) {
            QFile p(m_o.stats + QStringLiteral(".pulse"));
            m_pulse = p.open(QIODevice::ReadOnly) ? p.readAll().trimmed().toInt() : m_o.pulse;
            if (!m_pulse) m_level = -1;
        }
        const auto now = Clock::now();
        const double span = ms(now - m_reportAt) / 1000.0;
        m_reportAt = now;
        auto list = [](Samples &v) {
            QJsonArray a;
            for (double x : v.values) a.append(std::round(x * 10000) / 10000);
            v.clear();
            return a;
        };
        const int n = m_frames.count;
        emitEvent({{"event", "frames"}, {"fps", n / span}, {"span", span}, {"count", n}, {"frame_ms", list(m_frames)},
                   {"cpu_ms", list(m_cpu)}, {"gpu_ms", list(m_gpu)},
                   {"size", QJsonArray{width(), height()}}, {"exposed", isExposed()}});
        if (n == 0 && !m_tick.isActive()) m_tick.start(0);  // resume after a hidden period
    }

    void emitEvent(QJsonObject o)
    {
        o["id"] = m_o.id;
        o["wall"] = wall();
        const QByteArray line = QJsonDocument(o).toJson(QJsonDocument::Compact) + '\n';
        if (m_out.isOpen()) {
            m_out.write(line);
            m_out.flush();
        } else if (o["event"] != QLatin1String("frames")) {
            std::fwrite(line.constData(), 1, line.size(), stdout);
            std::fflush(stdout);
        }
    }

    Options m_o;
    QOpenGLContext m_ctx;
    bool m_ready = false;
    QString m_capture;
    QFile m_out;
    QTimer m_tick, m_report;
    GLuint m_program = 0, m_vao = 0, m_queries[kQueries]{};
    bool m_pending[kQueries]{};
    int m_queryIndex = 0, m_pulse = 0, m_level = -1;
    bool m_instanced = false;
    float m_distance = 5;
    std::vector<Instance> m_instances;
    Samples m_frames, m_cpu, m_gpu;
    Clock::time_point m_start = Clock::now(), m_last = Clock::now(), m_deadline = Clock::now(), m_reportAt = Clock::now();
};

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    QCommandLineParser cli;
    cli.setApplicationDescription("Black Swan OpenGL workloads");
    cli.addHelpOption();
    cli.addPositionalArgument("mode", "cube, swarm or field");
    for (auto [name, help] : std::initializer_list<std::pair<const char *, const char *>>{
             {"size", "window size WxH"}, {"fps", "frame limit, 0 for none"}, {"vsync", "0 or 1"},
             {"count", "number of cubes"}, {"complexity", "extra shader iterations"}, {"seed", "random seed"},
             {"id", "identifier"}, {"stats", "JSON lines output"}, {"pulse", "latency pattern period in ms"},
             {"seconds", "exit after this many seconds"}, {"screenshot", "save one frame to this file"}})
        cli.addOption({name, help, name});
    cli.addOption({"no-instancing", "draw each cube separately"});
    cli.process(app);

    Options o;
    o.mode = cli.positionalArguments().value(0, "cube");
    if (!QStringList{"cube", "swarm", "field"}.contains(o.mode)) cli.showHelp(2);
    o.id = cli.isSet("id") ? cli.value("id") : o.mode;
    o.stats = cli.value("stats");
    if (cli.isSet("size")) {
        const auto p = cli.value("size").split('x');
        o.size = QSize(p.value(0).toInt(), p.value(1).toInt());
        if (o.size.isEmpty()) cli.showHelp(2);
    }
    o.fps = cli.value("fps").toDouble();
    o.vsync = cli.value("vsync") != QLatin1String("0");
    o.count = o.mode == QLatin1String("swarm") ? std::max(1, cli.isSet("count") ? cli.value("count").toInt() : 500) : 1;
    o.complexity = cli.isSet("complexity") ? std::max(0, cli.value("complexity").toInt()) : (o.mode == QLatin1String("field") ? 16 : 0);
    if (cli.isSet("seed")) o.seed = cli.value("seed").toUInt();
    o.pulse = cli.value("pulse").toInt();
    o.instancing = !cli.isSet("no-instancing");

    QSurfaceFormat f;
    f.setRenderableType(QSurfaceFormat::OpenGL);
    f.setVersion(3, 3);
    f.setProfile(QSurfaceFormat::CoreProfile);
    f.setDepthBufferSize(24);
    f.setSwapInterval(o.vsync ? 1 : 0);
    QSurfaceFormat::setDefaultFormat(f);

    Work w(o);
    w.show();
    if (cli.isSet("screenshot"))
        QTimer::singleShot(1500, &w, [&] { w.capture(cli.value("screenshot")); });
    if (cli.isSet("seconds")) QTimer::singleShot(int(cli.value("seconds").toDouble() * 1000), &app, &QCoreApplication::quit);
    return app.exec();
}
