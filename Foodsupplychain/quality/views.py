from django.shortcuts import render,redirect
from django.contrib import messages

from admins.models import restaurant_details,restaurant_order,modules_registration,temp_table
from admins.crypto_utils import load_rsa_public_key,encrypt_message,generate_rsa_keys,load_rsa_private_key,generate_random_aes_key
from django.core.mail import send_mail
from django.shortcuts import redirect
from django.contrib import messages
import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from django.contrib import messages
from django.http import HttpResponse, Http404
from django.core.files.base import ContentFile
from django.shortcuts import redirect
import random
from datetime import date

def qu_register(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        category = request.POST.get("category")



        # Check if the email address is a valid Gmail address
        if not email.endswith('@gmail.com'):
            messages.error(request, "Only Gmail addresses are allowed.")
            return render(request, 'quality/qu_register.html')

        # Check if the email is unique
        if modules_registration.objects.filter(email=email).exists():
            messages.error(request, "This email address is already registered.")
            return render(request, 'quality/qu_register.html')

        # Save the new registration
        obj = modules_registration(name=name, email=email, phone_number=phone, category=category)
        obj.save()

        messages.info(request, "Quality Registration Successful")
        return render(request, 'quality/qu_register.html')



    return render(request,'quality/qu_register.html')

def qu_login(request):
    try:
        if request.method == "POST":
            print(1)
            email = request.POST.get('email')
            password = request.POST.get('password')
            print(2)
            users = modules_registration.objects.get(email=email, password=password)
            if users:
                users.qu_login=True
                users.save()

                messages.info(request, "Quality Login Successful")
                print(5)
                return redirect('/qu_home/')
            return render(request,'quality/qu_register.html')
        return render(request, 'quality/qu_register.html')
    except:

        return redirect('/qu_login/')
    
def qu_home(request):
    return render(request,'quality/qu_home.html')

def qu_encrypt(request):
    data = temp_table.objects.filter(su_done=True)

    # Encrypt records that haven't been encrypted or decrypted
    for item in data:
        if not item.q_encrypt and not item.q_decrypt:
            item.dec_Carbon_Footprint = encrypt_message(str(item.Carbon_Footprint))  # Convert float to string
            item.dec_Water_Usage = encrypt_message(str(item.Water_Usage))
            item.dec_Energy_Consumption = encrypt_message(str(item.Energy_Consumption))
            item.dec_raw_material = encrypt_message(str(item.raw_material))
            item.dec_manufacturing_date = encrypt_message(str(item.manufacturing_date))
            item.dec_expiry_date = encrypt_message(str(item.expiry_date))
            item.dec_storage_method = encrypt_message(str(item.storage_method))
            item.q_encrypt = True
            item.q_decrypt = False
            item.save()

    # Extract unique client IDs
    client_ids = data.values_list('client_id', flat=True).distinct()

    context = {
        'data': data,
        'client_ids': client_ids
    }
    return render(request, "quality/sus_detail.html", context)

def details(request):
        data = temp_table.objects.filter(su_done=True)

    # Get distinct client IDs from the filtered data
        client_ids = data.values_list('client_id', flat=True).distinct()

    # Fetch the first record where f_getkey is True and payment is done
        getkey = data.filter(q_getkey=True).first()

    # Fetch the first record where f_keycheck is True
        keycheck = temp_table.objects.filter(q_keycheck=True).first()

    # Prepare the context to pass to the template
        context = {
        'data': data,
        'client_ids': client_ids,
        'getkey': getkey,
        'keycheck': keycheck,
       }

    # Render the template with the context
   
        return render(request, 'quality/qu_encrypt.html',context)

    
def q_getkey(request, id):
    try:
        logged_in_user = modules_registration.objects.filter(qu_login=True).first()
    except modules_registration.DoesNotExist:
        messages.error(request, "No logged-in user found.")
        return redirect('/details/')

    try:
        temp_table_records = temp_table.objects.filter(client_id=id)
        if not temp_table_records.exists():
            raise temp_table.DoesNotExist
    except temp_table.DoesNotExist:
        messages.error(request, "Record not found.")
        return redirect('/details/')

    # Load and export the private key
    private_key = generate_random_aes_key()

    # Save the base64-encoded key in each record
    for record in temp_table_records:
        record.q_key = private_key
        record.save()

    # Send the base64-encoded key via email
    send_mail(
        f"{logged_in_user.category} Decryption Key",
        'Hi {0},\nYour decryption key is:\n\n{1}\n\nKindly use this key to decrypt the records.\n\nThank you.'.format(
            logged_in_user.name, private_key),
        'vetrim.surya@gmail.com',
        [logged_in_user.email],
        fail_silently=False,
    )

    # Mark the key as sent for each record
    for record in temp_table_records:
        record.q_getkey = True
        record.save()

    messages.info(request, f"Decryption key sent successfully.")
    return redirect('/qu_home/')


def q_check_key(request, id):
    # Retrieve the queryset based on client_id
    d = temp_table.objects.filter(client_id=id)
    print(d)

    if not d.exists():
        messages.error(request, "No record found for the given client ID.")
        return redirect('/qu_home/')

    if request.method == "POST":
        keyenter = request.POST.get('keyenter')

        # Iterate through the queryset and update each record
    for record in d:
        record.q_keyenter = keyenter
        record.save()

    for data in d:
        if data.q_key == keyenter:
            data.q_keycheck = True
            data.q_encrypt = False
            data.q_decrypt = True
            data.save()

        else:
            messages.error(request, 'Wrong Key')
    verified= temp_table.objects.filter(q_keycheck=True)
    if verified:
        messages.info(request,"Key verified successfully")
        return redirect('/qu_encrypt/')
    else:
        return redirect('/details/')
    

def q_analyze(request):
    data = temp_table.objects.filter(f_decrypt=True)
    client_ids = data.values_list('client_id', flat=True).distinct()
    qudone=temp_table.objects.filter(qu_done=True).first()
    context = {
        'data': data,
        'client_ids': client_ids,
        'qu_done':qudone



    }
    return render(request,'quality/q_analyze.html',context)


def qu_analyze(request):
    data = temp_table.objects.filter(q_decrypt=True)
    return render(request,'quality/qu_analyze.html',{'data':data})


import pandas as pd
from django.contrib import messages
from django.shortcuts import redirect

def qu_calculate(request, id):
    try:
        # Load dataset
        df = pd.read_csv('D:/food_project/FoodSupplyChain/Foodsupplychain/dataset/qu.csv')

        # Debugging: Check column names
        print(f"Columns in df: {df.columns.tolist()}")

        # Required columns
        required_columns = {'item', 'raw_material', 'quality_checking', 'quality_assurance', 'quality_assurance_percentage'}
        missing_columns = required_columns - set(df.columns)
        if missing_columns:
            raise KeyError(f"Missing columns in the DataFrame: {', '.join(missing_columns)}")

        # Ensure numeric values in 'quality_assurance_percentage'
        df['quality_assurance_percentage'] = pd.to_numeric(df['quality_assurance_percentage'], errors='coerce')
        df.fillna({'quality_assurance_percentage': df['quality_assurance_percentage'].mean()}, inplace=True)

        # Process the data in 'temp_table'
        data_list = temp_table.objects.filter(client_id=id)

        for data in data_list:
            print(f"Processing: {data.food_name}")

            # Check for matching food item in the dataset
            item_data = df[df['item'] == data.food_name]

            if item_data.empty:
                messages.error(request, f"No matching data for {data.food_name}.")
                continue

            # Calculate the average quality checking, assurance, and percentage for the matched item
            avg_quality_checking = item_data['quality_checking'].mode()[0]
            avg_quality_assurance = item_data['quality_assurance'].mode()[0]
            avg_quality_percentage = item_data['quality_assurance_percentage'].mean()

            # Set these as the predicted values for the item
            data.quality_checking = avg_quality_checking
            data.quality_assurance = avg_quality_assurance
            data.quality_assurance_percentage = avg_quality_percentage

            # Mark the item as processed and update status
            data.qu_done = True
            data.status = "Quality Assurance Analysis Done"
            data.save()

            messages.info(request, f"{data.client_id}: Quality Assurance Analysis Successfully Completed for {data.food_name}")

    except Exception as e:
        print(f"An error occurred: {e}")
        messages.error(request, "An unexpected error occurred during quality assurance analysis.")

    return redirect('/qu_analyze/')







def q_report(request):
    data = temp_table.objects.filter(qu_done=True)
    client_ids = data.values_list('client_id', flat=True).distinct()
    view = temp_table.objects.filter(qu_done=True).first()
    context = {
        'data': data,
        'client_ids': client_ids,
        'view':view


    }

    return render(request, 'quality/q_report.html', context)


def qu_report(request):
    data=temp_table.objects.filter(qu_done=True)
    return render(request,"quality/qu_report.html",{'data':data})


def qu_generate_pdf(request, id):
    # Retrieve queryset of temp_table objects or return 404 if not found
    try:
        users = temp_table.objects.filter(client_id=id)
        reg = restaurant_details.objects.get(client_id=id)
        if not users.exists():
            raise Http404("No records found for the specified client ID.")
    except temp_table.DoesNotExist:
        raise Http404("Records not found")

    title = "Comprehensive Restaurant and Food Supply Chain Solutions for Efficient Operations and Sustainability"
    project_id = f"Restaurant ID: {id}"

    # Prepare content for the PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()

    # Custom styles
    style_title = ParagraphStyle(
        'Title',
        parent=styles['Title'],
        fontName='Helvetica-Bold',
        fontSize=16,
        textColor=colors.red,  # Title color changed to red
        alignment=1,  # Center alignment
        spaceAfter=12  # Space below title
    )
    style_project_id = ParagraphStyle(
        'ProjectID',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        textColor=colors.black,  # Project ID color changed to red
        alignment=1,  # Center alignment
        spaceAfter=12  # Space below project ID
    )
    style_section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        textColor=colors.red,  # Section heading color changed to red
        alignment=0,  # Left alignment
        spaceAfter=12  # Space below section headings
    )
    style_table_space = ParagraphStyle(
        'TableSpace',
        parent=styles['Normal'],
        spaceBefore=15  # Space before each table
    )
    style_normal = styles['Normal']

    # Title and Project ID
    title_paragraph = Paragraph(title, style_title)
    project_id_paragraph = Paragraph(project_id, style_project_id)
    elements = [title_paragraph, project_id_paragraph]

    # Helper function to create tables
    def create_table(data):
        table = Table(data, colWidths=[6 * cm, 10 * cm])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.red),  # Table header background changed to red
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),  # Header text color is white
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),  # Align Field and Value content to the center
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ]))
        return table

    # Iterate over each user in the queryset and add their data to the PDF
    for user in users:
        sustainability_report_data = [
            ["Field", "Value"],
            ["Project ID", user.Br_id],
            ["Food Name", user.food_name],
            ["Raw Material", user.raw_material],
            ["Quality Checking", user.quality_checking],
            ["Quality Assurance", user.quality_assurance],
            ["Quality Assurance(%)", user.quality_assurance_percentage],
                 ["Carbon Footprint (kg CO2e)", user.Carbon_Footprint],
            ["Water Usage (liters)", user.Water_Usage],
            ["Energy Consumption (kWh)", user.Energy_Consumption],
            ["Manufacturing Date", user.manufacturing_date],
             ["Expiry Date", user.expiry_date],
              ["Raw Material", user.raw_material],
               ["Storage Method", user.storage_method],
         
        ]

        section_heading = Paragraph(f"QUALITY REPORT FOR {user.Br_id}:", style_section_heading)
        elements.append(section_heading)
        elements.append(create_table(sustainability_report_data))
        elements.append(Paragraph("", style_table_space))  # Add extra space before the next table

    # Build the PDF
    doc.build(elements)

    pdf_data = buffer.getvalue()
    buffer.close()

    # Prepare HTTP response with PDF data
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{title}_{id}.pdf"'
    response.write(pdf_data)

    # Save PDF file to the model field
    for user in users:
        user.q_report.save(f"{title}_{user.Br_id}.pdf", ContentFile(pdf_data))
        user.qview = True
        user.save()
    reg.d_report.save(f"{title}.pdf", ContentFile(pdf_data))
    reg.pdf_done = True
    reg.dl_approve = False
    reg.dl_reject = False
    reg.f_approve = False
    reg.f_reject = False
    reg.save()

    messages.info(request, f"{id}: Quality Report Generated Successfully")

    # Redirect after generating PDF
    return redirect('/qu_report/')

def qu_logout(request):
    messages.info(request,"Quality Logout Successful")
    return redirect('/')