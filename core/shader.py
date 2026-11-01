from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader
import glm


class Shader:
    def __init__(self, vert_path, frag_path):
        with open(vert_path, "r") as f:
            vert_src = f.read()
        with open(frag_path, "r") as f:
            frag_src = f.read()

        self.program = compileProgram(
            compileShader(vert_src, GL_VERTEX_SHADER),
            compileShader(frag_src, GL_FRAGMENT_SHADER),
        )

    def use(self):
        glUseProgram(self.program)

    def set_mat4(self, name, value):
        loc = glGetUniformLocation(self.program, name)
        glUniformMatrix4fv(loc, 1, GL_FALSE, glm.value_ptr(value))

    def set_vec3(self, name, value):
        loc = glGetUniformLocation(self.program, name)
        glUniform3fv(loc, 1, glm.value_ptr(value))

    def set_float(self, name, value):
        glUniform1f(glGetUniformLocation(self.program, name), float(value))

    def set_int(self, name, value):
        glUniform1i(glGetUniformLocation(self.program, name), value)

    def set_vec2(self, name, value):
        glUniform2fv(glGetUniformLocation(self.program, name), 1, glm.value_ptr(value))

    def set_vec4(self, name, value):
        loc = glGetUniformLocation(self.program, name)
        glUniform4fv(loc, 1, glm.value_ptr(value))
