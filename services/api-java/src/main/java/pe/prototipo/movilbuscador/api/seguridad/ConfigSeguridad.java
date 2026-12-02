package pe.prototipo.movilbuscador.api.seguridad;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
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
import org.springframework.security.web.firewall.FirewalledRequest;
import org.springframework.security.web.firewall.HttpFirewall;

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
     * Sin cortafuegos de Spring Security. El {@code StrictHttpFirewall} rechaza siempre una URI que no
     * esta normalizada (p. ej. {@code /v1/revisiones/../captura}), y eso no se puede apagar; la API en
     * Python la enruta tal cual (el {@code {id}} es {@code ..}) y responde 401 o 404. Aqui no hace
     * falta: el camino lo decide {@code Desvio} como Starlette, no hay recursos estaticos, y la sesion y
     * el rol los controla {@link Acceso} en cada ruta (no hay reglas de autorizacion por patron de URL
     * que un camino raro pudiera saltarse).
     */
    @Bean
    public WebSecurityCustomizer cortafuegos() {
        HttpFirewall ninguno = new HttpFirewall() {
            @Override
            public FirewalledRequest getFirewalledRequest(HttpServletRequest request) {
                return new FirewalledRequest(request) {
                    @Override
                    public void reset() {
                    }
                };
            }

            @Override
            public HttpServletResponse getFirewalledResponse(HttpServletResponse response) {
                return response;
            }
        };
        return web -> web.httpFirewall(ninguno);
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
