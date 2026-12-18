
// Close mobile navigation after selecting a link

document.querySelectorAll(".navbar-nav .nav-link").forEach(function(link) {

    link.addEventListener("click", function() {

        const navbar = document.querySelector("#mainNavbar");

        if (navbar.classList.contains("show")) {

            const collapse = bootstrap.Collapse.getOrCreateInstance(navbar);

            collapse.hide();

        }

    });

});
