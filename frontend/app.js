const API_URL = "http://127.0.0.1:8000/api";

async function cargarSintomas() {
  const res = await fetch(`${API_URL}/sintomas`);
  const sintomas = await res.json();
  const contenedor = document.getElementById("lista-sintomas");

  contenedor.innerHTML = sintomas
    .map(
      (s) => `
        <label class="checkbox-item">
            <input type="checkbox" value="${s.codigo}">
            <span>${s.descripcion} <small>(${s.categoria})</small></span>
        </label>
    `,
    )
    .join("");
}

async function cargarHistorial() {
  const res = await fetch(`${API_URL}/historial`);
  const historial = await res.json();
  const tbody = document.getElementById("tabla-historial");

  tbody.innerHTML = historial
    .map(
      (h) => `
        <tr>
            <td>${h.equipo_nombre}</td>
            <td>${h.titulo}</td>
            <td><span class="badge ${h.gravedad}">${h.gravedad}</span></td>
            <td>${new Date(h.fecha_registro).toLocaleString()}</td>
        </tr>
    `,
    )
    .join("");
}

document
  .getElementById("btn-diagnosticar")
  .addEventListener("click", async () => {
    const equipo = document.getElementById("equipo").value.trim();
    const checkboxes = document.querySelectorAll(
      "#lista-sintomas input:checked",
    );
    const sintomas = Array.from(checkboxes).map((cb) => cb.value);

    if (!equipo || sintomas.length === 0) {
      alert("Ingresa el equipo y selecciona al menos un síntoma.");
      return;
    }

    const res = await fetch(`${API_URL}/diagnosticar`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ equipo_nombre: equipo, sintomas }),
    });

    const data = await res.json();
    const divRes = document.getElementById("resultado");
    divRes.classList.remove("oculto");

    divRes.innerHTML = data.diagnosticos
      .map(
        (d) => `
        <div class="card">
            <h3>${d.titulo} <span class="badge ${d.gravedad}">${d.gravedad}</span></h3>
            <p>${d.descripcion}</p>
            <h4>Pasos sugeridos:</h4>
            <pre>${d.pasos_solucion}</pre>
        </div>
    `,
      )
      .join("");

    cargarHistorial();
  });

document.getElementById("btn-limpiar").addEventListener("click", () => {
  document
    .querySelectorAll("#lista-sintomas input:checked")
    .forEach((cb) => (cb.checked = false));
  document.getElementById("resultado").classList.add("oculto");
});

cargarSintomas();
cargarHistorial();
