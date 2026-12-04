#version 300 es

in vec4 a_position;
uniform mat4 u_worldViewProjection;
out vec3 v_dir;

void main() {
    v_dir = a_position.xyz;     // the vertex position is the lookup direction
    gl_Position = u_worldViewProjection * a_position;
}