#version 300 es

in vec3 a_position;   // random point in [0,1) inside the snow box
in float a_seed;      // random number per flake

uniform mat4 u_viewProjection;
uniform vec3 u_camPos;
uniform vec3 u_box;            // size of the snow volume
uniform float u_time;
uniform float u_speed;
uniform float u_wind;
uniform float u_size;
uniform float u_viewportHeight;

out float v_fade;

void main() {
    vec3 p = a_position * u_box;

    // Fall (each flake at a slightly different speed) and sway
    p.y -= u_speed * u_time * (0.7 + 0.6 * a_seed);
    p.x += sin(u_time * 0.7 + a_seed * 40.0) * 0.3 + u_wind * u_time * (0.5 + 0.5 * a_seed);
    p.z += cos(u_time * 0.5 + a_seed * 25.0) * 0.3;

    // Wrap: height stays between the ground (0) and u_box.y,
    // x and z are wrapped around the camera so the snow always surrounds it
    vec3 world;
    world.y = mod(p.y, u_box.y);
    world.x = u_camPos.x - u_box.x * 0.5 + mod(p.x - u_camPos.x + u_box.x * 0.5, u_box.x);
    world.z = u_camPos.z - u_box.z * 0.5 + mod(p.z - u_camPos.z + u_box.z * 0.5, u_box.z);

    gl_Position = u_viewProjection * vec4(world, 1.0);

    // Smaller when far away
    gl_PointSize = clamp(u_size * u_viewportHeight / gl_Position.w, 1.0, 32.0);

    // Fade out near the top and bottom of the volume
    v_fade = smoothstep(0.0, 1.0, world.y) * smoothstep(u_box.y, u_box.y - 1.0, world.y);
}