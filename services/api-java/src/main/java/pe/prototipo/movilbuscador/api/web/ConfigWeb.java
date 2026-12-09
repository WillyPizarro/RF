package pe.prototipo.movilbuscador.api.web;

import jakarta.servlet.DispatcherType;
import org.apache.catalina.core.StandardHost;
import org.springframework.boot.tomcat.TomcatConnectorCustomizer;
import org.springframework.boot.tomcat.TomcatContextCustomizer;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.Ordered;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/** Filtro de traza (primero en la cadena), interceptor de HEAD/OPTIONS y valvula de errores de Tomcat. */
@Configuration
public class ConfigWeb implements WebMvcConfigurer {

    @Bean
    public FilterRegistrationBean<FiltroTraza> filtroTraza() {
        FilterRegistrationBean<FiltroTraza> registro = new FilterRegistrationBean<>(new FiltroTraza());
        registro.setOrder(Ordered.HIGHEST_PRECEDENCE);
        registro.setDispatcherTypes(DispatcherType.REQUEST, DispatcherType.ERROR);
        registro.addUrlPatterns("/*");
        return registro;
    }

    @Bean
    public TomcatContextCustomizer valvulaErrores() {
        return contexto -> {
            if (contexto.getParent() instanceof StandardHost host) {
                host.setErrorReportValveClass(ValvulaErrores.class.getName());
            }
        };
    }

    /**
     * El conector deja pasar lo que uvicorn deja pasar, para que la API responda como Starlette: %2F
     * se decodifica, la barra invertida no se rechaza (Desvio da 404) y TRACE llega a Spring (405 con el
     * Allow de la ruta, no el de Tomcat).
     */
    @Bean
    public TomcatConnectorCustomizer conectorComoUvicorn() {
        return conector -> {
            conector.setEncodedSolidusHandling("decode");
            // Bytes que no son UTF-8 en el camino (/v1/revisiones/%E9): uvicorn los deja pasar y la ruta
            // responde (401, 404...). Con ISO-8859-1 Tomcat no los rechaza; el camino de Starlette sale
            // de FiltroTraza.camino (UTF-8 con reemplazo), no de Tomcat.
            conector.setURIEncoding("ISO-8859-1");
            conector.setAllowBackslash(true);
            conector.setAllowTrace(true);
        };
    }

    @Override
    public void addInterceptors(InterceptorRegistry registro) {
        registro.addInterceptor(new InterceptorMetodos());
    }
}
