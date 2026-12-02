package pe.prototipo.movilbuscador.api.web;

import jakarta.servlet.DispatcherType;
import org.apache.catalina.core.StandardHost;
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

    @Override
    public void addInterceptors(InterceptorRegistry registro) {
        registro.addInterceptor(new InterceptorMetodos());
    }
}
