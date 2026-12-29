layout(location = 0) in vec3 position;
layout(location = 1) in vec3 normal;
layout(location = 2) in vec3 hsl;
layout(location = 3) in vec4 offset;   // xyz position, w scale
layout(location = 4) in vec4 spin;     // xyz rotation speed, w phase
layout(location = 5) in vec4 tint;     // x hue shift

uniform mat4 viewProjection;
uniform float time;

out vec3 vHsl;
out vec3 vNormal;

mat3 rotation(vec3 a) {
    vec3 c = cos(a), s = sin(a);
    mat3 x = mat3(1, 0, 0, 0, c.x, s.x, 0, -s.x, c.x);
    mat3 y = mat3(c.y, 0, -s.y, 0, 1, 0, s.y, 0, c.y);
    mat3 z = mat3(c.z, s.z, 0, -s.z, c.z, 0, 0, 0, 1);
    return z * y * x;
}

void main() {
    mat3 r = rotation(spin.xyz * time + spin.w);
    vHsl = vec3(hsl.x + tint.x, hsl.yz);
    vNormal = r * normal;
    gl_Position = viewProjection * vec4(offset.xyz + r * (position * offset.w), 1.0);
}
