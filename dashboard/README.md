# Dashboard — Sistema General de Ingresos

Cliente web del API GraphQL. Lo sirve el propio backend en http://127.0.0.1:8000/dashboard/
(ver el [README principal](../README.md) para levantar MySQL y el API).

| Archivo | Qué contiene |
|---|---|
| `index.html` | Login, encabezado, menú, selector de período compartido y las secciones |
| `app.js` | Sesión (token en `sessionStorage`), peticiones GraphQL, navegación por permisos, resumen financiero y dashboard administrativo (usuarios, cuentas, conceptos, roles y permisos) |
| `graficas.js` | Sección **Gráficas** (Unidad III, actividad 4): por cuenta y de la empresa, con Chart.js |
| `styles.css` | Estilos |

Secciones (cada una se dibuja solo si `myAccess` trae sus permisos de lectura):

```
Login
└── Aplicación
    ├── Resumen financiero        #/financiero         generalBalance
    ├── Gráficas
    │   ├── Por cuenta            #/graficas/cuenta    accountFinancialSeries + accountBalance + generalBalance
    │   └── Empresa               #/graficas/empresa   companyFinancialSeries + generalBalance
    └── Administración
        ├── Usuarios              #/admin/usuarios
        ├── Cuentas               #/admin/cuentas
        ├── Conceptos             #/admin/conceptos
        └── Roles y permisos      #/admin/roles
```

Reglas del cliente:

- El backend es la única fuente de verdad: cada pantalla es una consulta con `Authorization: Bearer`.
- La empresa sale de `myAccess`; el cliente no elige otra empresa.
- Los importes llegan como texto (`"1800.00"`). Se muestran tal cual con separador de miles; para
  dibujar, Chart.js recibe `Number(texto)`, pero los tooltips usan el texto original. Las
  comprobaciones se hacen en centavos con `BigInt`.
- Si el token falta o el API lo rechaza, se vuelve al login sin dejar datos en pantalla.

Las notas de las actividades 1 a 3 del dashboard están en
[entregas_anteriores/README_dashboard_hasta_actividad3.md](../entregas_anteriores/README_dashboard_hasta_actividad3.md).
