#version 330 core
in vec2 UV;

uniform vec4 uColor;
uniform sampler2D uTex;
uniform int uUseTex;

out vec4 FragColor;

void main()
{
    vec4 c = uColor;
    if (uUseTex == 1)
        c *= texture(uTex, UV);   // texto: branco com alpha, tingido por uColor
    FragColor = c;
}
