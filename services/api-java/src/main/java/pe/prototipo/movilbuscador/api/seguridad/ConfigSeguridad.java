package pe.prototipo.movilbuscador.api.seguridad;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.annotation.web.configuration.WebSecurityCustomizer;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.firewall.StrictHttpFirewall;

/**
 * Spring Security (ADR-0021 punto 3): sin sesion HTTP (STATELESS), sin CSRF (no hay cookies), sin
 * formulario de login ni autenticacion basica, y sin sus cabeceras por defecto (Cache-Control lo pone
 * FiltroTraza una sola vez, 1.7). La sesion y el rol los resuelve {@link Acceso} en cada ruta, despues
 * de resolverla, para conservar el orden de respuestas de la API en Python (404/405 antes que 401,
 * 401/403 antes que 422).
 */
@Configuration
@EnableWebSecurity
public class ConfigSeguridad {

    @Bean
    public SecurityFilterChain cadena(HttpSecurity http) throws Exception {
        http.csrf(AbstractHttpConfigurer::disable)
                .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
                .httpBasic(AbstractHttpConfigurer::disable)
                .formLogin(AbstractHttpConfigurer::disable)
                .logout(AbstractHttpConfigurer::disable)
                .requestCache(AbstractHttpConfigurer::disable)
                .anonymous(AbstractHttpConfigurer::disable)
                .headers(AbstractHttpConfigurer::disable)
                .authorizeHttpRequests(a -> a.anyRequest().permitAll());
        return http.build();
    }

    /**
     * Los caminos raros no se rechazan en el cortafuegos de Spring Security (que responderia distinto
     * que la API en Python): siguen hasta el enrutador y reciben su 404 o 405 con el formato del contrato.
     */
    @Bean
    public WebSecurityCustomizer cortafuegos() {
        StrictHttpFirewall f = new StrictHttpFirewall();
        f.setUnsafeAllowAnyHttpMethod(true);
        f.setAllowSemicolon(true);
        f.setAllowUrlEncodedSlash(true);
        f.setAllowUrlEncodedDoubleSlash(true);
        f.setAllowUrlEncodedPeriod(true);
        f.setAllowUrlEncodedPercent(true);
        f.setAllowBackSlash(true);
        f.setAllowNull(true);
        f.setAllowUrlEncodedCarriageReturn(true);
        f.setAllowUrlEncodedLineFeed(true);
        f.setAllowUrlEncodedParagraphSeparator(true);
        f.setAllowUrlEncodedLineSeparator(true);
        f.setAllowedHeaderNames(n -> true);
        f.setAllowedHeaderValues(v -> true);
        f.setAllowedParameterNames(n -> true);
        f.setAllowedParameterValues(v -> true);
        f.setAllowedHostnames(h -> true);
        return web -> web.httpFirewall(f);
    }

    /**
     * Sin usuarios de Spring Security: los usuarios estan en Supabase Auth (ADR-0003). Asi Spring Boot
     * no genera ni imprime una clave por defecto al arrancar (ADR-0021 punto 7).
     */
    @Bean
    public UserDetailsService sinUsuarios() {
        return new InMemoryUserDetailsManager();
    }
}
