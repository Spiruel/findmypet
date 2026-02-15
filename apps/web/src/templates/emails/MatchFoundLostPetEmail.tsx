export interface MatchFoundLostPetEmailProps {
  petType: 'cat' | 'dog';
  matchPercentage: number;
  originalReport: {
    petName?: string;
    description: string;
    location: string;
    reportDate: string;
    imageUrl: string;
  };
  matchedReport: {
    location: string;
    reportDate: string;
    imageUrl: string;
    contactEmail?: string;
    contactPhone?: string;
    description?: string;
  };
}

export function renderMatchFoundLostPetEmail({
  petType,
  matchPercentage,
  originalReport,
  matchedReport,
}: MatchFoundLostPetEmailProps): string {
  return `
    <!DOCTYPE html>
    <html>
      <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Potential Match Found for Your Lost ${petType}</title>
        <style>
          body {
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
          }
          .header {
            background-color: #4F46E5;
            color: white;
            padding: 20px;
            text-align: center;
            border-radius: 8px 8px 0 0;
          }
          .content {
            background-color: #ffffff;
            padding: 20px;
            border: 1px solid #e5e7eb;
            border-radius: 0 0 8px 8px;
          }
          .match-details {
            background-color: #F3F4F6;
            padding: 15px;
            border-radius: 8px;
            margin: 20px 0;
          }
          .image-container {
            margin: 20px 0;
          }
          .image {
            max-width: 100%;
            height: auto;
            border-radius: 8px;
          }
          .contact-info {
            background-color: #EEF2FF;
            padding: 15px;
            border-radius: 8px;
            margin-top: 20px;
          }
          .button {
            background-color: #4F46E5;
            color: white;
            padding: 12px 24px;
            text-decoration: none;
            border-radius: 6px;
            display: inline-block;
            margin-top: 20px;
          }
        </style>
      </head>
      <body>
        <div class="header">
          <h1>Potential Match Found!</h1>
          <p>We've found a possible match for your lost ${petType}</p>
        </div>
        
        <div class="content">
          <p>Dear Pet Owner,</p>
          
          <p>We're excited to inform you that we've found a potential match for your lost ${petType} 
          with a <strong>${matchPercentage}% match confidence</strong>.</p>

          <div class="match-details">
            <h2>Your Original Report</h2>
            <p><strong>Pet Name:</strong> ${originalReport.petName || 'Not provided'}</p>
            <p><strong>Description:</strong> ${originalReport.description}</p>
            <p><strong>Last Seen:</strong> ${originalReport.location}</p>
            <p><strong>Report Date:</strong> ${originalReport.reportDate}</p>
            <div class="image-container">
              <img src="${originalReport.imageUrl}" alt="Your ${petType}" class="image">
            </div>
          </div>

          <div class="match-details">
            <h2>Matched Report Details</h2>
            <p><strong>Location Found:</strong> ${matchedReport.location}</p>
            <p><strong>Report Date:</strong> ${matchedReport.reportDate}</p>
            ${matchedReport.description ? `<p><strong>Description:</strong> ${matchedReport.description}</p>` : ''}
            <div class="image-container">
              <img src="${matchedReport.imageUrl}" alt="Matched ${petType}" class="image">
            </div>
          </div>

          ${(matchedReport.contactEmail || matchedReport.contactPhone) ? `
            <div class="contact-info">
              <h2>Contact Information</h2>
              ${matchedReport.contactEmail ? `<p><strong>Email:</strong> ${matchedReport.contactEmail}</p>` : ''}
              ${matchedReport.contactPhone ? `<p><strong>Phone:</strong> ${matchedReport.contactPhone}</p>` : ''}
            </div>
          ` : ''}

          <p>Please review the details and images carefully. If you believe this is your pet, 
          contact the finder using the information above.</p>

          <a href="https://findmypet.ai/search" class="button">View Match Details</a>

          <p style="margin-top: 30px;">
            Best regards,<br>
            The FindMyPet.ai Team
          </p>
        </div>
      </body>
    </html>
  `;
}
