document.addEventListener("DOMContentLoaded", function () {
    // Navigation between pages
    document.querySelector("button[onclick*='index.html']").addEventListener("click", function () {
        window.location.href = "index.html";
    });
  
    document.querySelector("button[onclick*='AboutUs.html']").addEventListener("click", function () {
        window.location.href = "AboutUs.html";
    });
  
    document.querySelector("button[onclick*='ContactUs.html']").addEventListener("click", function () {
        window.location.href = "ContactUs.html";
    });
  
    document.querySelector("button[onclick*='Appointment.html']").addEventListener("click", function () {
        window.location.href = "Appointment.html";
    });
  
      const form = document.querySelector("form");
      const errorContainer = document.createElement("div");
      errorContainer.id = "error-messages";
      errorContainer.style.color = "red";
      errorContainer.style.marginTop = "10px";
      form.parentNode.insertBefore(errorContainer, form);
    
      form.addEventListener("submit", function (event) {
        event.preventDefault(); 
          let errors = [];
          errorContainer.innerHTML = ""; 
          const firstName = document.getElementById("First-name").value.trim();
          const lastName = document.getElementById("last-name").value.trim();
          const gender = document.getElementById("Gender").value;
          const mobile = document.getElementById("Mobile").value.trim();
          const dateOfBirth = document.getElementById("Date-of-birth").value;
          const email = document.getElementById("Email").value.trim();
          const language = document.getElementById("Language").value;
          const petType = document.getElementById("Pet-type").value;
          const message = document.getElementById("Message").value.trim();
    
          // Validate first name
          if (!firstName.match(/^[A-Za-z]+$/)) {
              errors.push("First name must contain only letters.");
          }
          else if (firstName.length > 20) {
              errors.push("First name can not exceed 20 characters.");
          }
    
          // Validate last name
          if (!lastName.match(/^[A-Za-z]+$/)) {
              errors.push("Last name must contain only letters.");
          }
          else if (lastName.length > 20) {
              errors.push("Last name can not exceed 20 characters.");
          }
    
          // Validate gender
          if (gender === "") {
              errors.push("Please select a gender.");
          }
    
          // Validate mobile
          if (!mobile.match(/^05[0-9]{8}$/)) {
              errors.push("Mobile number must start with 05.");
          }
          else if (mobile.length !== 10) {
              errors.push("Mobile number must be exactly 10 digits.");
          }
    
          // Validate date of birth
          if (dateOfBirth === "") {
              errors.push("Date of birth is required.");
          }
    
          // Validate email
          if (!email.match(/^[^\s@]+@[^\s@]+\.[^\s@]+$/)) {
              errors.push("Invalid email address format.");
          }
    
          // Validate language
          if (language === "") {
              errors.push("Please select a language.");
          }
    
          // Validate pet type
          if (petType === "") {
              errors.push("Please select your pet type.");
          }
    
          // Validate message
          if (message === "") {
              errors.push("Message is required.");
          }
          else if (message.length > 200) {
              errors.push("First name can not exceed 200 characters.");
          }
    
    
          // Display errors
          if (errors.length > 0) {
              errors.forEach(error => {
                  const errorParagraph = document.createElement("p");
                  errorParagraph.textContent = error;
                  errorContainer.appendChild(errorParagraph);
              });}
              else{
                const formData = {
                    firstname: firstName,
                    lastname: lastName,
                    gender: gender,
                    mobile: mobile,
                    dateOfBirth: dateOfBirth,
                    email: email,
                    language: language,
                    petType: petType,
                    message: message
                };
        
                fetch("http://localhost:3000/contact-us", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(formData)
                })
                .then(response => {
                    if (!response.ok) throw new Error("Server error");
                    return response.text();
                })
                .then(data => {
                    alert("Data received successfully");
                    form.reset(); 
                })
                .catch(error => {
                    alert("there an error ");
                    console.error("Fetch error:", error);
                });
              }
        }
      );
    }
  );
      

   

