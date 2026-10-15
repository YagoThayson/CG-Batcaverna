#version 330 core
layout (location = 0) in vec2 aPos;   // canto do quad, de (0,0) a (1,1)
layout (location = 1) in vec2 aUV;

uniform vec2 uPos;     // canto superior esquerdo, em pixels da janela
uniform vec2 uSize;    // largura e altura, em pixels da janela
uniform vec2 uScreen;  // tamanho da janela

out vec2 UV;

void main()
{
    vec2 p = uPos + aPos * uSize;
    gl_Position = vec4(p.x / uScreen.x * 2.0 - 1.0,
                       1.0 - p.y / uScreen.y * 2.0,
                       0.0, 1.0);
    UV = aUV;
}
