// create an appoitment ticket after input
function createTicket(event) {
    event.preventDefault(); 
    let errorMessage = '';

    const ownername = document.getElementById('ownerName').value.trim();
    const petname = document.getElementById('petName').value.trim();
    const petType = document.getElementById('petType').value.trim();
    const email = document.getElementById('email').value.trim();
    const phone = document.getElementById('phone').value.trim();
    const date = document.getElementById('date').value;
    const time = document.getElementById('time').value;

    if (!ownername || ownername.length < 3) {
        errorMessage += 'Owner name must be at least 3 characters long.\n';
    }
    if (!petname || petname.length < 2) {
        errorMessage += 'Pet name must be at least 2 characters long.\n';
    }
    if (!petType) {
        errorMessage += 'Please select a pet type.\n';
    }
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        errorMessage += 'Invalid email format.\n';
    }
    if (!/^\d{10}$/.test(phone)) {
        errorMessage += 'Phone number must be exactly 10 digits.\n';
    }
    if (!date) {
        errorMessage += 'Please select a date.\n';
    }
    if (!time) {
        errorMessage += 'Please select a time.\n';
    }
    if (errorMessage) {
        alert(errorMessage); // Display all collected errors
    }
    
    // take input from the form to display it 
    const data = {
    ownername : document.getElementById('ownerName').value,
    petname  : document.getElementById('petName').value,
    petType  : document.getElementById('petType').value,
    email : document.getElementById('email').value,
    phone : document.getElementById('phone').value,
    date : document.getElementById('date').value,
    time : document.getElementById('time').value ,
    massege : document.getElementById('message').value};

    fetch('http://localhost:3000/submit-appoitment', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Network response was not ok');
          }
            return response.json();
        })
        .then(responseData =>{

            
            const main = document.getElementsByTagName('main')[0];
            
            const ticketdiv = document.createElement('div');
            main.appendChild(ticketdiv); //the div is the space where the ticket would be displayed
            ticketdiv.classList.add('ticket');
            const typo = document.createElement('p');
            typo.innerHTML = `<p>Welcome ${responseData.ownername}</p><p> your pet appoitment ${responseData.petname} is on ${responseData.date} at ${responseData.time} </p> please come 10 minutes earlier <p> your appoitment ID is ${responseData.appointmentID}</p> <p><b>this display is considered as a ticket</b></p>`;
            ticketdiv.appendChild(typo); // append the text to the div 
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

