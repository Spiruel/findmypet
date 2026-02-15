export interface MatchFoundReporterEmailProps {
  petType: 'cat' | 'dog';
  matchPercentage: number;
  foundReport: {
    location: string;
    reportDate: string;
    imageUrl: string;
    description?: string;
  };
  lostReport: {
    petName?: string;
    description: string;
    lastSeenLocation: string;
    reportDate: string;
    imageUrl: string;
    contactEmail?: string;
    contactPhone?: string;
  };
}

export function renderMatchFoundReporterEmail({
  petType,
  matchPercentage,
  foundReport,
  lostReport,
}: MatchFoundReporterEmailProps): string {
  return `
    <!DOCTYPE html>
    <html>
      <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Potential Owner Found for the ${petType} You Reported</title>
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
          <h1>Potential Owner Found!</h1>
          <p>We've found a possible match for the ${petType} you reported</p>
        </div>
        
        <div class="content">
          <p>Dear Pet Finder,</p>
          
          <p>Thank you for reporting a found ${petType}. We've identified a potential match 
          with a <strong>${matchPercentage}% match confidence</strong> to a lost pet in our database.</p>

          <div class="match-details">
            <h2>Your Found Pet Report</h2>
            <p><strong>Location Found:</strong> ${foundReport.location}</p>
            <p><strong>Report Date:</strong> ${foundReport.reportDate}</p>
            ${foundReport.description ? `<p><strong>Description:</strong> ${foundReport.description}</p>` : ''}
            <div class="image-container">
              <img src="${foundReport.imageUrl}" alt="Found ${petType}" class="image">
            </div>
          </div>

          <div class="match-details">
            <h2>Lost Pet Report Details</h2>
            ${lostReport.petName ? `<p><strong>Pet Name:</strong> ${lostReport.petName}</p>` : ''}
            <p><strong>Description:</strong> ${lostReport.description}</p>
            <p><strong>Last Seen:</strong> ${lostReport.lastSeenLocation}</p>
            <p><strong>Report Date:</strong> ${lostReport.reportDate}</p>
            <div class="image-container">
              <img src="${lostReport.imageUrl}" alt="Lost ${petType}" class="image">
            </div>
          </div>

          ${(lostReport.contactEmail || lostReport.contactPhone) ? `
            <div class="contact-info">
              <h2>Owner's Contact Information</h2>
              ${lostReport.contactEmail ? `<p><strong>Email:</strong> ${lostReport.contactEmail}</p>` : ''}
              ${lostReport.contactPhone ? `<p><strong>Phone:</strong> ${lostReport.contactPhone}</p>` : ''}
            </div>
          ` : ''}

          <p>If you believe this is a match, please contact the pet owner using the information above.</p>

          <a href="https://findmypet.ai/search" class="button">View Match Details</a>

          <p style="margin-top: 30px;">
            Thank you for helping reunite pets with their families!<br>
            The FindMyPet.ai Team
          </p>
        </div>
      </body>
    </html>
  `;
}
