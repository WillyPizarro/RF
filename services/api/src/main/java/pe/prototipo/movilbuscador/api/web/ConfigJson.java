package pe.prototipo.movilbuscador.api.web;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import tools.jackson.core.JsonGenerator;
import tools.jackson.databind.JacksonModule;
import tools.jackson.databind.SerializationContext;
import tools.jackson.databind.ValueSerializer;
import tools.jackson.databind.module.SimpleModule;

import pe.prototipo.movilbuscador.api.util.JsonPython;
import pe.prototipo.movilbuscador.api.util.Py;

/**
 * Las respuestas JSON escriben los numeros con decimales como {@code json.dumps} de Python
 * ({@code repr(float)}: 1e-05, 1e+16, 100.0) y el nulo de {@link JsonPython} como null.
 */
@Configuration
public class ConfigJson {

    @Bean
    public JacksonModule numerosComoPython() {
        SimpleModule m = new SimpleModule("numeros-como-python");
        ValueSerializer<Double> doble = new ValueSerializer<>() {
            @Override
            public void serialize(Double valor, JsonGenerator gen, SerializationContext ctxt) {
                gen.writeNumber(Py.reprFloat(valor));
            }
        };
        m.addSerializer(Double.class, doble);
        m.addSerializer(Double.TYPE, doble);
        m.addSerializer(Float.class, new ValueSerializer<>() {
            @Override
            public void serialize(Float valor, JsonGenerator gen, SerializationContext ctxt) {
                gen.writeNumber(Py.reprFloat(valor.doubleValue()));
            }
        });
        @SuppressWarnings("unchecked")
        Class<Object> claseNulo = (Class<Object>) JsonPython.NULO.getClass();
        m.addSerializer(claseNulo, new ValueSerializer<>() {
            @Override
            public void serialize(Object valor, JsonGenerator gen, SerializationContext ctxt) {
                gen.writeNull();
            }
        });
        return m;
    }
}
