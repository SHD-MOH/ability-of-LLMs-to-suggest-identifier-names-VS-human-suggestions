// create an appoitment ticket after input
function createTicket(event) {
    event.preventDefault(); 
    let errorMessages = '';

    const ownerName = document.getElementById('ownerName').value.trim();
    const petName = document.getElementById('petName').value.trim();
    const petType = document.getElementById('petType').value.trim();
    const email = document.getElementById('email').value.trim();
    const phoneNumber = document.getElementById('phoneNumber').value.trim();
    const appointmentDate = document.getElementById('appointmentDate').value;
    const appointmentTime = document.getElementById('appointmentTime').value;

    if (!ownerName || ownerName.length < 3) {
        errorMessages += 'Owner name must be at least 3 characters long.\n';
    }
    if (!petName || petName.length < 2) {
        errorMessages += 'Pet name must be at least 2 characters long.\n';
    }
    if (!petType) {
        errorMessages += 'Please select a pet type.\n';
    }
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        errorMessages += 'Invalid email format.\n';
    }
    if (!/^\d{10}$/.test(phoneNumber)) {
        errorMessages += 'Phone number must be exactly 10 digits.\n';
    }
    if (!appointmentDate) {
        errorMessages += 'Please select a appointmentDate.\n';
    }
    if (!appointmentTime) {
        errorMessages += 'Please select a appointmentTime.\n';
    }
    if (errorMessages) {
        alert(errorMessages); // Display all collected errors
    }
    
    // take input from the form to display it 
    const appointmentData = {
    ownerName : document.getElementById('ownerName').value,
    petName  : document.getElementById('petName').value,
    petType  : document.getElementById('petType').value,
    email : document.getElementById('email').value,
    phoneNumber : document.getElementById('phoneNumber').value,
    appointmentDate : document.getElementById('appointmentDate').value,
    appointmentTime : document.getElementById('appointmentTime').value ,
    massege : document.getElementById('message').value};

    fetch('http://localhost:3000/submit-appoitment', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(appointmentData)
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Network response was not ok');
          }
            return response.json();
        })
        .then(responseData =>{

            
            const body = document.getElementsByTagName('body')[0];
            
            const ticketDiv = document.createElement('div');
            body.appendChild(ticketDiv); //the div is the space where the ticket would be displayed
            ticketDiv.classList.add('ticket');
            const ticketText = document.createElement('p');
            ticketText.innerHTML = `<p>Welcome ${responseData.ownerName}</p><p> your pet appoitment ${responseData.petName} is on ${responseData.appointmentDate} at ${responseData.appointmentTime} </p> please come 10 minutes earlier <p> your appoitment ID is ${responseData.appointmentID}</p> <p><b>this display is considered as a ticket</b></p>`;
            ticketDiv.appendChild(ticketText); // append the text to the div 
            const form = event.target.closest('form');

            if (form) {
                form.reset(); // reset the form
            }
            
        })
    

        .catch(error => {
            alert("there is an error "+error);})


}

// function call with event listener
const submitButton = document.getElementById('submit');
submitButton.addEventListener('click',createTicket);

