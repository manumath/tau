// Menú lateral plegado (PLAN.md §53): se aplica antes de pintar la página para que no salte. Se carga sin
// defer en <head>. La elección la guarda static/js/acciones.js (data-accion="plegar-lateral").
try {
  if (localStorage.getItem('tau-menu') === 'plegado') document.documentElement.dataset.lateral = 'plegado';
  // Grupos del menú que la persona dejó abiertos (menú largo) o cerró (menú corto), PLAN.md §54 y §78: claves separadas
  // por espacios; estilos/entrada.css los muestra u oculta.
  for (const cual of ['abiertos', 'cerrados']) {
    const grupos = localStorage.getItem('tau-grupos-' + cual);
    if (grupos) document.documentElement.dataset[cual] = grupos;
  }
} catch (e) { /* sin almacenamiento (modo privado): menú desplegado */ }
